if [ -d "/app/.heroku/" ] || [ -d "/app/.scalingo/" ] || [ "${GITHUB_ACTIONS}" = "true" ]; then
  python3 -m VexoraBypassBot
else
  python3 update.py && python3 -m VexoraBypassBot
fi
