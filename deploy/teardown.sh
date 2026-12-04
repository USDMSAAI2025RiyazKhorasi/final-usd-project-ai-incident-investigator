#!/usr/bin/env bash
# Tear down the AI Incident Investigator demo on AWS Lightsail.
#
# NOTE: on Lightsail, STOPPING an instance does NOT stop billing — only
# deleting the instance (and releasing the static IP) ends the meter.
#
#   ./teardown.sh          # delete everything billable
#   ./teardown.sh stop     # just stop the app (still billed ~$24/mo)
set -euo pipefail
REGION="${AWS_REGION:-us-east-1}"
INSTANCE="aii-demo"
STATIC_IP="aii-demo-ip"
KEYPAIR="aii-key"
ALARM="aii-demo-billing-50"

if [[ "${1:-}" == "stop" ]]; then
  echo "Stopping app services on the instance (instance keeps billing)..."
  ssh -i ~/.ssh/aii/aii-key -o StrictHostKeyChecking=no "ubuntu@$(aws lightsail get-static-ip \
    --static-ip-name "$STATIC_IP" --region "$REGION" --query 'staticIp.ipAddress' --output text)" \
    'sudo systemctl stop aii-api aii-ui; cd ~/repo && docker compose -f infra/docker-compose.yml down'
  echo "Stopped. Remember: still billed until the instance is deleted."
  exit 0
fi

echo "==> Deleting CloudWatch billing alarm"
aws cloudwatch delete-alarms --alarm-names "$ALARM" --region "$REGION" 2>/dev/null || true

echo "==> Deleting Lightsail instance $INSTANCE"
aws lightsail delete-instance --instance-name "$INSTANCE" --region "$REGION" \
  --query 'operations[0].status' --output text 2>/dev/null || echo "  (already gone)"

echo "==> Releasing static IP $STATIC_IP"
aws lightsail release-static-ip --static-ip-name "$STATIC_IP" --region "$REGION" 2>/dev/null || echo "  (already released)"

echo "==> Deleting key pair $KEYPAIR"
aws lightsail delete-key-pair --key-pair-name "$KEYPAIR" --region "$REGION" 2>/dev/null || echo "  (already gone)"

echo
echo "Done. Verify nothing remains:"
echo "  aws lightsail get-instances --region $REGION --query 'instances[].name'"
echo "  aws lightsail get-static-ips --region $REGION --query 'staticIps[].name'"
