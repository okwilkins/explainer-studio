{
  pkgs,
  packages,
}:
let
  gpuLibPath = "/run/opengl-driver/lib:${pkgs.libglvnd}/lib:${
    pkgs.lib.makeLibraryPath [
      pkgs.vulkan-loader
      pkgs.stdenv.cc.cc.lib
    ]
  }";
in
pkgs.mkShell {
  packages = [
    packages.python
    packages.breeze-tts
    packages.download-breeze-model
    packages.breeze-voice-server

    pkgs.ffmpeg
    pkgs.poppler-utils
    pkgs.vulkan-tools

    pkgs.ruff
    pkgs.ty
    pkgs.nixfmt
    pkgs.npins
    (pkgs.writers.writePython3Bin "update-pins" { doCheck = false; } ../scripts/update_pins.py)
    pkgs.git
    pkgs.curl
  ];

  shellHook = ''
    export EXPLAINER_ROOT="''${EXPLAINER_ROOT:-$PWD}"
    export PYTHONPATH="$EXPLAINER_ROOT/src''${PYTHONPATH:+:$PYTHONPATH}"

    export LD_LIBRARY_PATH="${gpuLibPath}''${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    if [ -f /run/opengl-driver/share/vulkan/icd.d/nvidia_icd.json ] && [ -z "''${VK_ICD_FILENAMES:-}" ]; then
      export VK_ICD_FILENAMES=/run/opengl-driver/share/vulkan/icd.d/nvidia_icd.json
    fi
  '';
}
