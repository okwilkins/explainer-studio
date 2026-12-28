{
  pkgs,
  pythonPackages,
}:
let
  inherit (pkgs) lib rustPlatform;
  pin = (lib.importJSON ../npins/sources.json).pins.manimgx;
  src = builtins.fetchTarball {
    inherit (pin) url;
    sha256 = pin.hash;
  };

  buildFonts =
    pname:
    pythonPackages.buildPythonPackage (finalAttrs: {
      inherit pname;
      src = "${src}/fonts/${pname}";
      version = (lib.importTOML "${finalAttrs.src}/pyproject.toml").project.version;
      pyproject = true;
      build-system = [ pythonPackages.uv-build ];

      # nixpkgs ships a newer uv_build. Keep the upstream minimum.
      postPatch = ''
        sed -i -E 's/(uv_build>=[0-9.]+),<[0-9.]+/\1/' pyproject.toml
      '';

      dontWrapPythonPrograms = true;
    });

  manimgx-fonts = buildFonts "manimgx-fonts";
  manimgx-fonts-cjk = buildFonts "manimgx-fonts-cjk";

  mitexVersion = (lib.importTOML "${src}/rust/mitex-spec-gen/Cargo.toml").package.version;
  mitex = pkgs.typstPackages."mitex_${lib.replaceStrings [ "." ] [ "_" ] mitexVersion}";
  target = pkgs.stdenv.hostPlatform.rust.cargoShortTarget;

  manimgx = pythonPackages.buildPythonPackage {
    pname = "manimgx";
    version = lib.removePrefix "v" pin.version;
    inherit src;
    pyproject = true;

    cargoRoot = "rust";
    cargoDeps = rustPlatform.importCargoLock {
      lockFile = "${src}/rust/Cargo.lock";
      allowBuiltinFetchGit = true;
    };

    nativeBuildInputs = [
      rustPlatform.cargoSetupHook
      rustPlatform.maturinBuildHook
      pkgs.pkg-config
    ];
    buildInputs = [
      pkgs.ffmpeg
      pkgs.x264
      pkgs.zstd
    ];

    # Supply the matching Typst package without downloading it in the sandbox.
    env.MITEX_PACKAGE = "${mitex}/lib/typst-packages/mitex/${mitexVersion}";
    postPatch = ''
      rm rust/mitex-spec-gen/build.rs
    '';

    # Cargo's links overrides skip the upstream codec downloads. Compile only
    # ManimGX's C interfaces and link them against FFmpeg and x264 from nixpkgs.
    preBuild = ''
      $CC -fPIC -c rust/ffmpeg/src/shim.c -o audio.o
      $AR rcs libaudio_shim.a audio.o
      $CC -fPIC -c rust/x264/src/shim.c -o video.o
      $AR rcs libvideo_shim.a video.o

      mkdir -p .cargo
      cat >> .cargo/config.toml <<EOF
      [target.${target}.ffmpeg]
      rustc-link-search = ["native=$PWD"]
      rustc-link-lib = ["static=audio_shim", "avformat", "avcodec", "avutil", "swresample"]
      [target.${target}.x264]
      rustc-link-search = ["native=$PWD"]
      rustc-link-lib = ["static=video_shim", "x264"]
      EOF
    '';

    # ManimGX looks beside its extension for the software Vulkan driver.
    postInstall = ''
      lavapipe="$out/${pythonPackages.python.sitePackages}/manimgx/lavapipe"
      mkdir -p "$lavapipe"
      ln -s ${pkgs.mesa}/lib/libvulkan_lvp.so "$lavapipe/"
    '';

    dependencies = [
      manimgx-fonts
      manimgx-fonts-cjk
      pythonPackages.isosurfaces
      pythonPackages.networkx
      pythonPackages.numpy
      pythonPackages.pillow
      pythonPackages.skia-pathops
      pythonPackages.svgelements
      pythonPackages.typer
      pythonPackages.typing-extensions
    ];

    dontWrapPythonPrograms = true;
    pythonImportsCheck = [ "manimgx" ];
  };
in
{
  inherit manimgx manimgx-fonts manimgx-fonts-cjk;
}
