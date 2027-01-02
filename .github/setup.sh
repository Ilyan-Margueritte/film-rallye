#!/usr/bin/env bash
# Prépare Bloodshot (version figée) sur une machine GitHub Ubuntu 24.04.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
sudo apt-get update -qq
sudo apt-get install -y -qq --no-install-recommends clang clang-20 glslc zlib1g-dev rsync unzip curl xz-utils pkg-config \
  libfribidi-dev libfreetype-dev libharfbuzz-dev libfontconfig-dev libpng-dev libcairo2-dev libexif-dev libglu1-mesa-dev \
  libicu-dev libwayland-dev libxcb1-dev libxkbcommon-dev libvulkan-dev mesa-vulkan-drivers \
  fonts-noto-core fonts-dejavu-core fonts-liberation
cd "$RUNNER_TEMP"
curl -fsSL --retry 3 -o wgpu.zip https://github.com/gfx-rs/wgpu-native/releases/download/v29.0.1.1/wgpu-linux-x86_64-release.zip
echo "95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a  wgpu.zip" | sha256sum -c -
mkdir -p ~/.local/opt/wgpu-29 ff
unzip -qo wgpu.zip -d ~/.local/opt/wgpu-29
curl -fsSL --retry 3 -o ff.tar.xz https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/autobuild-2026-11-30-12-45/ffmpeg-n8.1.3-1018-g945159fc5b-linux64-gpl-shared-8.1.tar.xz
echo "e74164b65c9ea1487ace76af2c1ff7b3b1476bd4d62bd584b0fd986e0a8f3222  ff.tar.xz" | sha256sum -c -
tar -xJf ff.tar.xz -C ff --strip-components=1
sudo cp -a ff/include/. /usr/local/include/
sudo cp -a ff/lib/lib*.so* /usr/local/lib/
sudo cp -a ff/bin/. /usr/local/bin/
sudo cp -a ~/.local/opt/wgpu-29/include/. /usr/local/include/
sudo cp -a ~/.local/opt/wgpu-29/lib/libwgpu_native.* /usr/local/lib/
sudo ldconfig
# Bloodshot utilise #embed (C23) : le clang 18 par défaut ne le connaît pas.
sudo ln -sf /usr/bin/clang-20 /usr/local/bin/clang
clang --version | head -1
