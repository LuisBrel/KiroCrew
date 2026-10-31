#!/bin/zsh
# Load the user's existing login-shell provider credentials without storing
# them in the LaunchAgent plist or the router source. KiroCrew stores provider
# keys in the login Keychain, so hydrate any key absent from the shell there.
export USER="${USER:-$(id -un)}"
router_dir="${0:A:h}"
exec /bin/zsh -lic '
if [[ -z "${LMSTUDIO_API_KEY:-}" ]]; then
  LMSTUDIO_API_KEY="$(security find-generic-password -a "$USER" -s "KiroCrew LM Studio API" -w 2>/dev/null)"
  export LMSTUDIO_API_KEY
fi
if [[ -z "${OPENROUTER_API_KEY:-}" ]]; then
  OPENROUTER_API_KEY="$(security find-generic-password -a "$USER" -s "KiroCrew OpenRouter API" -w 2>/dev/null)"
  export OPENROUTER_API_KEY
fi
if [[ -z "${DEEPSEEK_API_KEY:-}" ]]; then
  DEEPSEEK_API_KEY="$(security find-generic-password -a "$USER" -s "KiroCrew DeepSeek API" -w 2>/dev/null)"
  export DEEPSEEK_API_KEY
fi
python_bin="$(command -v python3)"
if [[ -z "$python_bin" ]]; then
  print -u2 "model-router launcher: python3 is not available"
  exit 127
fi
exec "$python_bin" "$1/model-router.py"
' model-router-launch "$router_dir"
