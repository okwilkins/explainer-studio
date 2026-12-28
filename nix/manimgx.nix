{
  pkgs,
  pythonPackages,
}:
let
  inherit (pkgs) lib;
  inherit (pkgs.stdenv.hostPlatform) system;
  pins = (lib.importJSON ../npins/sources.json).pins;

  buildWheel =
    pin: attrs:
    let
      fields = lib.splitString "-" (baseNameOf pin.url);
    in
    pythonPackages.buildPythonPackage (
      {
        pname = lib.replaceStrings [ "_" ] [ "-" ] (builtins.head fields);
        version = builtins.elemAt fields 1;
        format = "wheel";
        src = pkgs.fetchurl { inherit (pin) url hash; };
        doCheck = false;
      }
      // attrs
    );

  manimgx-fonts = buildWheel pins.manimgx-fonts { };
  manimgx-fonts-cjk = buildWheel pins.manimgx-fonts-cjk { };

  manimgx = buildWheel pins."manimgx-${system}" {
    nativeBuildInputs = lib.optionals pkgs.stdenv.hostPlatform.isLinux [
      pkgs.autoPatchelfHook
    ];

    buildInputs = lib.optionals pkgs.stdenv.hostPlatform.isLinux [
      pkgs.stdenv.cc.cc.lib
      pkgs.vulkan-loader
    ];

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
