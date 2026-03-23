#!/usr/bin/env bash
set -euo pipefail

mkdir -p /root/.nanobot
chmod 700 /root/.nanobot || true

# Generate config.json from Fly secrets if available
if [ -n "${AI_GATEWAY_API_KEY:-}" ]; then
  # Build optional Telegram channels block
  CHANNELS_BLOCK=""
  if [ -n "${TELEGRAM_BOT_TOKEN:-}" ]; then
    ALLOW_FROM="${TELEGRAM_ALLOW_FROM:-}"
    CHANNELS_BLOCK=$(cat <<CHAN
,
  "channels": {
    "telegram": {
      "enabled": true,
      "token": "$TELEGRAM_BOT_TOKEN",
      "allowFrom": [${ALLOW_FROM}]
    }
  }
CHAN
)
  fi

  cat > /root/.nanobot/config.json <<CONF
{
  "providers": {
    "custom": {
      "apiKey": "$AI_GATEWAY_API_KEY",
      "apiBase": "https://ai-gateway.vercel.sh/v1"
    }
  },
  "agents": {
    "defaults": {
      "model": "google/gemini-2.5-flash-lite",
      "provider": "custom"
    }
  }${CHANNELS_BLOCK}
}
CONF
  chmod 600 /root/.nanobot/config.json
fi

if [ ! -f /root/.nanobot/config.json ]; then
  echo "nanobot: no config found and AI_GATEWAY_API_KEY not set"
  echo "Set the secret: fly secrets set AI_GATEWAY_API_KEY=vck_..."
  echo "Or bootstrap manually: fly ssh console -> nanobot onboard"
  exec tail -f /dev/null
fi

exec nanobot gateway
