# Runbook: model supply-chain alert (unsafe pickle or malicious model artifact)

Contain and investigate a model file that may execute code on load (pickle-based PyTorch / joblib / NumPy object arrays, Keras Lambda layers) or a tampered model.
Use when: modelscan / picklescan / registry scanning flags a model, a hub provider marks a repo unsafe, an advisory names a model or library you use, or a host that loaded a model behaves oddly.

OWASP: LLM03, LLM04. ATLAS: AML.T0010 (AI Supply Chain Compromise), AML.T0011.000 (User Execution: Unsafe AI Artifacts), AML.T0018 (Manipulate AI Model). ATT&CK: T1195.002 (Compromise Software Supply Chain), T1059.006 (Python). Controls: NIST SR-3, SR-4, SR-11, SI-3, SI-7, IR-4, CM-7. NIST AI RMF GOVERN 6.1, MANAGE 3.1; ISO/IEC 42001 A.10.3.

## Why it matters
Unpickling runs code chosen by whoever wrote the file. `torch.load` on an untrusted `.pt` / `.bin` without `weights_only=True`, `joblib.load`, `pickle.load`, `numpy.load(allow_pickle=True)` and `pandas.read_pickle` all execute it. Loading the file is the compromise; there is no separate "run" step.

## Trigger
- Scanner verdict: dangerous global (`os.system`, `subprocess.Popen`, `builtins.exec`, `builtins.eval`, `runpy._run_code`, `socket`, etc.)
- Hub or vendor advisory naming a repo / version you pulled
- EDR alert on a training or inference host: Python spawning shell, unexpected outbound connection right after model load

## Preconditions
- Inventory: which hosts, images, notebooks and pipelines pulled the artifact (registry download logs, image layers, pipeline logs)
- A clean isolated analysis VM or container with no credentials and no network
- Incident ticket; SOC engaged if any host loaded the file

## Steps

### 1. Stop further loads (15 min)
1. Quarantine the artifact in the internal registry (mark blocked / move to quarantine bucket). Do not delete: it is evidence.
2. Block the source: add repo / URL to the egress deny-list or model allow-list deny entry.
3. Pause pipelines that reference it (search configs):
```bash
gh search code "<org>/<repo-name>" --owner <your-org> --limit 100
grep -rn "<org>/<repo-name>\|<artifact-file-name>" ./ --include=*.py --include=*.yaml --include=*.yml --include=*.json --include=Dockerfile
```

### 2. Decide whether it was loaded anywhere
| Evidence source | Query |
|---|---|
| Registry / artifact store download logs | Downloads of the artifact path, caller identity, time |
| Hugging Face cache on hosts | `find / -path "*huggingface/hub/models--<org>--<repo>*" 2>/dev/null` |
| Container images | Dockerfiles and build logs that `COPY` or download the artifact; `docker history --no-trunc <image>` for the layer that added it |
| EDR | Process tree: `python` parent with `sh`, `bash`, `curl`, `powershell` children near load time |

```kql
DeviceProcessEvents
| where TimeGenerated > ago(14d)
| where InitiatingProcessFileName in~ ("python", "python3", "python.exe") and FileName in~ ("sh", "bash", "curl", "wget", "powershell.exe", "cmd.exe")
| project TimeGenerated, DeviceName, InitiatingProcessCommandLine, ProcessCommandLine
```
If any host loaded it: treat that host as compromised and hand to incident response (isolate, preserve, rotate every credential the host had, including cloud role sessions, HF tokens, registry tokens).

### 3. Analyse the artifact safely (isolated VM, no network)
```bash
sha256sum <artifact>                                                     # record hash for IOC
modelscan -p <artifact>
picklescan --path <artifact>
mkdir -p extracted && unzip -o <artifact> '*/data.pkl' -d extracted/ 2>/dev/null   # PyTorch zip format
python -m pickletools extracted/*/data.pkl | grep -nE "GLOBAL|STACK_GLOBAL|REDUCE"   # read-only disassembly, does not execute
```
Record each imported global and the arguments passed to it (commands, URLs, IPs). Those become IOCs for SOC.

Never call `torch.load`, `pickle.load` or `joblib.load` during analysis, even inside the VM, unless you are doing deliberate dynamic analysis in a disposable sandbox with network capture.

### 4. Hunt for the IOCs
```kql
DeviceNetworkEvents
| where TimeGenerated > ago(30d) and (RemoteUrl has "<ioc-domain>" or RemoteIP == "<ioc-ip>")
| summarize count() by DeviceName, InitiatingProcessCommandLine
```

### 5. Replace and harden
1. Get a clean version: safetensors from the original publisher, pinned to a commit SHA, hash recorded.
2. Change loaders across the codebase:
```bash
semgrep scan --config p/python --include "*.py" .          # look for pickle / torch.load findings
grep -rnE "torch\.load\(|pickle\.loads?\(|joblib\.load\(|allow_pickle=True|read_pickle\(|trust_remote_code=True" --include=*.py .
```
   Fix: `torch.load(path, weights_only=True)`, `use_safetensors=True`, `trust_remote_code=False` unless the code was reviewed and pinned by revision.
3. Registry gate: scan on ingest, reject pickle formats from external sources, require hash pin in deploy manifests.
4. Add to the [model risk assessment](../templates/model-vendor-risk-assessment.md) for that model.

## Verification
- Artifact quarantined, source blocked, no pipeline references remain
- No host loaded it, or every host that did is through IR
- Replacement artifact is safetensors, pinned, scanned clean
- Loader grep returns only reviewed, justified uses

## Rollback
Not applicable for the artifact. If a pipeline is blocked and business-critical, run it with the previous known-good pinned artifact, not the flagged one.

## Evidence to keep
- Artifact hash, source URL, commit, download time
- Scanner outputs and pickletools disassembly
- Load inventory (hosts, pipelines, images) and EDR results
- IOCs and hunt results
- Replacement artifact hash and registry policy change
