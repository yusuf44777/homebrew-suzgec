#!/usr/bin/env bash
# Ağ Süzgeci kurulumu:
#   curl -fsSL https://raw.githubusercontent.com/yusuf44777/homebrew-suzgec/main/install.sh | bash
set -euo pipefail
# git gerektirmesin diye arşivden kurulur
ARSIV="https://github.com/yusuf44777/homebrew-suzgec/archive/refs/heads/main.tar.gz"

if [[ "$(uname)" != "Darwin" ]]; then
  echo "Ağ Süzgeci şimdilik yalnızca macOS'ta çalışıyor."
  exit 1
fi

echo "→ Ağ Süzgeci kuruluyor…"
if command -v brew >/dev/null 2>&1; then
  if brew list --formula suzgec >/dev/null 2>&1; then
    brew update --quiet || true   # tap'i tazele, yoksa eski sürüm görünür
    brew upgrade yusuf44777/suzgec/suzgec || true
  else
    brew install yusuf44777/suzgec/suzgec
  fi
elif command -v uv >/dev/null 2>&1; then
  uv tool install --force "$ARSIV"
else
  python3 -m venv "$HOME/.suzgec/uygulama"
  "$HOME/.suzgec/uygulama/bin/pip" install -q --disable-pip-version-check --upgrade "$ARSIV"
  mkdir -p "$HOME/.local/bin"
  ln -sf "$HOME/.suzgec/uygulama/bin/suzgec" "$HOME/.local/bin/suzgec"
  case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.zshrc"
       echo "  ~/.local/bin PATH'e eklendi; yeni bir terminal aç." ;;
  esac
fi

if ! command -v claude >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/claude" ]; then
  echo
  echo "! Claude Code kurulu değil. https://claude.com/claude-code adresindeki adımlarla kur, sonra: claude auth login"
fi
echo
echo "✓ Hazır. Başlatmak için:  suzgec"
