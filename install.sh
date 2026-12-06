#!/usr/bin/env bash
# Ağ Süzgeci kurulumu:
#   curl -fsSL https://raw.githubusercontent.com/yusuf44777/homebrew-suzgec/main/install.sh | bash
set -euo pipefail
# git gerektirmesin diye arşivden kurulur
ARSIV="https://github.com/yusuf44777/homebrew-suzgec/archive/refs/heads/main.tar.gz"

if [[ "$(uname)" != "Darwin" ]]; then
  echo "Bu kurulum betiği yalnızca macOS içindir."
  echo "Windows'ta PowerShell'de çalıştır:"
  echo "  irm https://raw.githubusercontent.com/yusuf44777/homebrew-suzgec/main/install.ps1 | iex"
  echo "Linux şimdilik desteklenmiyor."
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
  uv tool install --force --refresh "$ARSIV"
else
  # Homebrew de uv de yok: uv'yi kur. (python3'e dokunulmaz; yeni bir Mac'te Xcode araçları penceresini açar.)
  echo "→ uv kuruluyor (Python'u kendisi indirir)…"
  curl -LsSf https://astral.sh/uv/install.sh | sh
  UV="$HOME/.local/bin/uv"
  [ -x "$UV" ] || UV="$(command -v uv || true)"
  if [ -z "$UV" ] || [ ! -x "$UV" ]; then
    echo "✗ uv kurulamadı. https://docs.astral.sh/uv/ adresindeki adımlarla kurup bu komutu tekrar çalıştır."
    exit 1
  fi
  "$UV" tool install --force --refresh --python 3.12 --python-preference only-managed "$ARSIV"
  "$UV" tool update-shell || true
  case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) echo "  ~/.local/bin PATH'e eklendi; yeni bir terminal aç." ;;
  esac
fi

if ! command -v claude >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/claude" ]; then
  echo
  echo "! Claude Code kurulu değil. Kurmak için:"
  echo "    curl -fsSL https://claude.ai/install.sh | bash"
  echo "  Sonra giriş yapmak için çalıştır:  claude"
  echo "  (ChatGPT hesabın varsa Claude yerine Codex CLI de olur: brew install --cask codex"
  echo "   ya da npm i -g @openai/codex, sonra: codex login)"
fi
echo
echo "✓ Hazır. Başlatmak için:  suzgec"
