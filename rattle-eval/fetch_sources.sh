#!/bin/sh
# Clone the sources used by build_corpus.py into src/. Commits are pinned in
# sources.lock; check them out after cloning when you need exact reproduction.
cd "$(dirname "$0")" || exit 1
mkdir -p src
clone() {
  [ -d "src/$2" ] || git clone --depth 1 "https://github.com/$1.git" "src/$2"
}
clone BurntSushi/ripgrep ripgrep
clone tokio-rs/tokio tokio
clone serde-rs/serde serde
clone clap-rs/clap clap
clone dtolnay/syn syn
clone wix/react-templates react-templates
clone bewerner/miniRT minirt
mkdir -p brlcad
for f in aet cube cornell traffic_light; do
  [ -f "brlcad/$f.rt" ] || curl -sL -o "brlcad/$f.rt" \
    "https://raw.githubusercontent.com/BRL-CAD/brlcad/main/db/$f.rt"
done
