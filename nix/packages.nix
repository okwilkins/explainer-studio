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
        breezeTts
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

  breeze-model = pkgs.fetchurl {
    url = "https://huggingface.co/HoppouAI/Breeze-TTS-2.cpp/resolve/e4fae6493ffb8bbeacc402d1b36f18dfa18fc8d5/breeze-tts-2-q8_0.gguf";
    sha256 = "a02bcc4b69b0601032727f8040c4942149b1b73aa0f69022fe5aaa6a8f0ef879";
    meta.license = lib.licenses.unfree;
  };

  modelRecipe = builtins.unsafeDiscardOutputDependency breeze-model.drvPath;

  download-breeze-model = pkgs.writeShellScriptBin "download-breeze-model" ''
    exec ${breeze-voice-server}/bin/breeze-voice-server --setup-model "$@"
  '';

  breeze-voice-server = pkgs.writers.writePython3Bin "breeze-voice-server" {
    doCheck = false;

    makeWrapperArgs = [
      "--prefix"
      "PATH"
      ":"
      (lib.makeBinPath [
        breezeTts
        pkgs.nix
      ])
      "--set"
      "BREEZE_MODEL_INSTALLABLE"
      "${modelRecipe}^out"
    ]
    ++ lib.optionals pkgs.stdenv.hostPlatform.isLinux [
      "--prefix"
      "LD_LIBRARY_PATH"
      ":"
      "/run/opengl-driver/lib:${pkgs.libglvnd}/lib:${pkgs.vulkan-loader}/lib"
    ];
  } ../scripts/breeze_voice_server.py;
in
{
  inherit
    python
    breeze-model
    download-breeze-model
    breeze-voice-server
    ;

  inherit (manimgxPkgs) manimgx manimgx-fonts manimgx-fonts-cjk;
  breeze-tts = breezeTts;
  explainer-studio = explainer-studio-pkg;

  default = python;
}
