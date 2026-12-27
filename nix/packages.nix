{
  pkgs,
  breezeTts,
}:
let
  inherit (pkgs) lib;
  pythonBase = pkgs.python314;
  pythonPackages = pythonBase.pkgs;

  manimgxPkgs = import ./manimgx.nix {
    inherit pkgs pythonPackages;
  };

  explainerSrc = lib.fileset.toSource {
    root = ./..;
    fileset = lib.fileset.unions [
      ../pyproject.toml
      ../src
    ];
  };

  explainer-studio-pkg = pythonPackages.buildPythonPackage {
    pname = "explainer-studio";
    version = "0.1.0";
    pyproject = true;
    src = explainerSrc;

    build-system = [ pythonPackages.hatchling ];

    dependencies = [
      manimgxPkgs.manimgx
      pythonPackages.faster-whisper
      pythonPackages.httpx
      pythonPackages.soundfile
      pythonPackages.typer
    ];

    dontWrapPythonPrograms = true;
    doCheck = false;
  };

  python = pythonBase.buildEnv.override {
    extraLibs = [
      explainer-studio-pkg
      manimgxPkgs.manimgx
      pythonPackages.faster-whisper
      pythonPackages.httpx
      pythonPackages.pytest
      pythonPackages.soundfile
      pythonPackages.typer
    ];
    makeWrapperArgs = [
      "--prefix"
      "PATH"
      ":"
      (lib.makeBinPath [
        pkgs.ffmpeg
        pkgs.poppler-utils
      ])
    ]
    ++ lib.optionals pkgs.stdenv.hostPlatform.isLinux [
      "--prefix"
      "LD_LIBRARY_PATH"
      ":"
      "/run/opengl-driver/lib:${pkgs.libglvnd}/lib:${pkgs.vulkan-loader}/lib"
    ];
  };

  breezeModelFile = "breeze-tts-2-q8_0.gguf";
  breezeModelSha256 = "a02bcc4b69b0601032727f8040c4942149b1b73aa0f69022fe5aaa6a8f0ef879";

  download-breeze-model = pkgs.writeShellApplication {
    name = "download-breeze-model";
    runtimeInputs = [
      pkgs.curl
      pkgs.coreutils
    ];
    text = ''
      set -euo pipefail
      model_dir="''${1:-models}"
      mkdir -p "$model_dir" "$model_dir/voices"
      target="$model_dir/${breezeModelFile}"
      hash="${breezeModelSha256}"
      url="https://huggingface.co/HoppouAI/Breeze-TTS-2.cpp/resolve/main/${breezeModelFile}"

      verify() {
        printf '%s  %s\n' "$hash" "$1" | sha256sum --status -c -
      }

      if [ -f "$target" ]; then
        if verify "$target"; then
          printf 'verified %s\n' "$target"
          exit 0
        fi
        printf 'checksum mismatch for %s, re-downloading\n' "$target" >&2
        rm -f "$target"
      fi

      part="$target.part"
      resume=()
      if [ -f "$part" ]; then
        resume=(-C -)
      fi
      printf 'downloading %s to %s\n' "${breezeModelFile}" "$target"
      curl -fL --retry 5 --retry-delay 3 --connect-timeout 15 "''${resume[@]}" -o "$part" "$url"
      verify "$part"
      mv -f "$part" "$target"
      printf 'ready %s\n' "$target"
    '';
  };

  breeze-voice-server = pkgs.writeShellApplication {
    name = "breeze-voice-server";
    runtimeInputs = [
      breezeTts
      download-breeze-model
    ];
    text = ''
      set -euo pipefail
      root="''${EXPLAINER_ROOT:-$PWD}"
      model_dir="$root/models"
      model="$model_dir/${breezeModelFile}"
      voices_dir="$model_dir/voices"
      port="''${BREEZE_PORT:-1923}"
      host="''${BREEZE_HOST:-127.0.0.1}"

      if [ ! -f "$model" ]; then
        download-breeze-model "$model_dir"
      fi
      mkdir -p "$voices_dir"

      export VK_ICD_FILENAMES="''${VK_ICD_FILENAMES:-/run/opengl-driver/share/vulkan/icd.d/nvidia_icd.json}"
      export LD_LIBRARY_PATH="/run/opengl-driver/lib:${pkgs.libglvnd}/lib:${pkgs.vulkan-loader}/lib:''${LD_LIBRARY_PATH:-}"

      exec breeze-server "$model" \
        --host "$host" \
        --port "$port" \
        --voices-dir "$voices_dir" \
        --lazy \
        --idle-unload 300 \
        "$@"
    '';
  };
in
{
  inherit
    python
    download-breeze-model
    breeze-voice-server
    ;
  inherit (manimgxPkgs) manimgx manimgx-fonts manimgx-fonts-cjk;
  breeze-tts = breezeTts;
  explainer-studio = explainer-studio-pkg;
  default = python;
}
