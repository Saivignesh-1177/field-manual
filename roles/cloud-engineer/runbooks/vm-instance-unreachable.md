# Runbook: VM / instance unreachable

Purpose: get a VM (Azure), EC2 instance (AWS) or Compute Engine instance (GCP) reachable again without widening its exposure, and find out why it went dark.

Use when: health checks fail, SSH/RDP/SSM/IAP times out, or the app on the VM stops answering and the platform says the VM is running.

## Trigger

- Load balancer marks the backend unhealthy, or
- Monitoring shows heartbeat lost, or
- An operator cannot connect through Bastion / SSM Session Manager / IAP.

## Preconditions

- You have read access to the VM, its network, and the activity/audit log; operator rights to restart.
- You know the VM's tier and whether it is stateful (local data on temp/instance-store disks is lost on redeploy/stop-start).
- Incident channel open if the VM serves production.

## Security first (2 minutes)

Before fixing, check whether someone changed something. Unreachable can mean an attacker locked you out or an over-eager rule change.

```bash
# Azure: writes on this VM, its NIC, NSG in the last 24h
az monitor activity-log list -g <rg> --offset 1d --query "[?contains(resourceId,'<vm-or-nsg-name>')].{t:eventTimestamp,who:caller,op:operationName.value,status:status.value}" -o table
# AWS: recent API calls on the instance
aws cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue=<instance-id> --max-results 20 --query 'Events[].[EventTime,EventName,Username]' --output table
# GCP: admin activity on the instance
gcloud logging read 'resource.type="gce_instance" AND resource.labels.instance_id="<instance-id>" AND logName:"cloudaudit.googleapis.com%2Factivity"' --freshness=1d --limit=20
```

If you see changes you cannot explain (new SG rule, password reset, extension install, key added to metadata): stop, page Security, preserve state (snapshot) before any restart.

## Steps

### 1. Is it running?

```bash
az vm get-instance-view -g <rg> -n <vm> --query "instanceView.statuses[].displayStatus" -o tsv
aws ec2 describe-instance-status --instance-ids <instance-id> --include-all-instances --query 'InstanceStatuses[].[InstanceState.Name,SystemStatus.Status,InstanceStatus.Status]' --output table
gcloud compute instances describe <vm> --zone <zone> --format="value(status)"
```

| Result | Meaning | Go to |
|---|---|---|
| Not running / stopped / deallocated | Stopped by someone or by policy | Step 6 (check log, then start) |
| AWS SystemStatus impaired | Host problem | Step 5 (stop/start moves host) |
| Running, InstanceStatus impaired / guest unhealthy | OS problem | Step 3 |
| Running and healthy | Network path problem | Step 2 |

### 2. Network path

```bash
# Azure: what NSG rules and routes apply, then test the flow
az network nic list-effective-nsg -g <rg> -n <nic>
az network nic show-effective-route-table -g <rg> -n <nic> -o table
az network watcher test-ip-flow -g <rg> --vm <vm> --direction Inbound --protocol TCP --local <vm-ip>:<port> --remote <source-ip>:50000
# AWS: Reachability Analyzer from source to the instance
aws ec2 create-network-insights-path --source <source-eni-or-instance-id> --destination <instance-id> --protocol tcp --destination-port <port>
aws ec2 start-network-insights-analysis --network-insights-path-id <nip-id>
aws ec2 describe-network-insights-analyses --network-insights-analysis-ids <nia-id> --query 'NetworkInsightsAnalyses[].[Status,NetworkPathFound,Explanations[0].ExplanationCode]'
# GCP: Connectivity Test
gcloud network-management connectivity-tests create ct-<vm> --source-ip-address=<source-ip> --destination-instance=projects/<project>/zones/<zone>/instances/<vm> --destination-port=<port> --protocol=TCP
gcloud network-management connectivity-tests describe ct-<vm> --format="value(reachabilityDetails.result)"
```

Fix the rule or route through IaC. Do not add 0.0.0.0/0 to "test". If you must open temporarily, scope to the bastion/IAP range (`35.235.240.0/20` for GCP IAP TCP forwarding) and the specific port.

### 3. Guest OS: read the console

```bash
az vm boot-diagnostics get-boot-log -g <rg> -n <vm> | tail -80
aws ec2 get-console-output --instance-id <instance-id> --latest --output text | tail -80
gcloud compute instances get-serial-port-output <vm> --zone <zone> | tail -80
```

Look for: kernel panic, fsck waiting for input, full root disk, failed mount in `/etc/fstab`, cloud-init errors, sshd failed, Windows update loop.

### 4. Run a command without network login

```bash
az vm run-command invoke -g <rg> -n <vm> --command-id RunShellScript --scripts "df -h; systemctl --failed; journalctl -p err -n 50"
aws ssm send-command --instance-ids <instance-id> --document-name AWS-RunShellScript --parameters 'commands=["df -h","systemctl --failed"]'
```

Windows: `--command-id RunPowerShellScript` (Azure), `AWS-RunPowerShellScript` (AWS). GCP has no agentless equivalent: use the interactive serial console (`gcloud compute connect-to-serial-port <vm> --zone <zone>`) if serial port access is enabled for that instance. Enabling serial port access is itself a security decision; record it and turn it off after.

### 5. Restart (escalating)

| Action | Data effect | Command |
|---|---|---|
| Reboot | none | `az vm restart -g <rg> -n <vm>` / `aws ec2 reboot-instances --instance-ids <id>` / `gcloud compute instances reset <vm> --zone <zone>` ⚠️ (reset is a hard reset) |
| ⚠️ Redeploy (Azure) | temp disk lost, moves host | `az vm redeploy -g <rg> -n <vm>` |
| ⚠️ Stop/start (AWS) | instance store lost, public IPv4 changes unless Elastic IP | `aws ec2 stop-instances --instance-ids <id>` then `start-instances` |

Snapshot the OS disk before any ⚠️ step if the VM is stateful or under investigation.

### 6. Was it stopped on purpose?

Check activity log (Security first section). Auto-shutdown schedules, budget actions and sandbox expiry automation stop VMs. Confirm with the owner before starting a VM someone else stopped.

## Verification

- [ ] Health probe green for 10 minutes
- [ ] Connect through the approved path (Bastion / SSM / IAP), not a new public rule
- [ ] No new Internet-facing rule left behind (`az network nic list-effective-nsg`, `aws ec2 describe-security-groups --group-ids <sg>`)

## Rollback

Any NSG/SG/firewall change made during the fix: revert the PR or remove the temporary rule; confirm with the same effective-rules command.

## Evidence to keep

- Activity/audit log extract for the window
- Console output screenshot or text
- Snapshot IDs taken
- Root cause and the IaC PR that fixed it

Controls: NIST 800-53 IR-4, AC-17, CM-3, SI-4.
