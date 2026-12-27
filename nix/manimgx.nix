{
  pkgs,
  pythonPackages,
}:
let
  inherit (pkgs) lib fetchurl;
  system = pkgs.stdenv.hostPlatform.system;

  manimgxWheels = {
    x86_64-linux = {
      url = "https://files.pythonhosted.org/packages/48/ad/c986e438bef78ab01dbd7f8a70898d7c2541fb8de3cc62c0fd85a977ba01/manimgx-0.1.1-cp313-abi3-manylinux_2_28_x86_64.whl";
      sha256 = "1afbccb6f5f27fa8e2ce27eb2c46d364afbbd559f35ae93d10b06f4f2db747a7";
    };
    aarch64-linux = {
      url = "https://files.pythonhosted.org/packages/e2/38/451e1af589cdd55d32dad0b3e34e03da5a445a3f88a1fd1d0d360f4c5c32/manimgx-0.1.1-cp313-abi3-manylinux_2_28_aarch64.whl";
      sha256 = "26ecbdbaf99d35aa62e4a363fc64689c8b40383cc98b6e31bbfac05bdb74957c";
    };
  };

  wheelSpec =
    manimgxWheels.${system} or (throw "manimgx wheel is not configured for system ${system}");

  manimgx-fonts = pythonPackages.buildPythonPackage {
    pname = "manimgx-fonts";
    version = "2026.9.26.post1";
    format = "wheel";

    src = fetchurl {
      url = "https://files.pythonhosted.org/packages/aa/2f/d7283e708fb06528e891d363e5380579209d98d3a6d1a98e25fdf5c2cdda/manimgx_fonts-2026.9.26.post1-py3-none-any.whl";
      sha256 = "e5e21178263ddec3eef9414d2b52a1c90ac01062d3e9067460f3359f854c3e17";
    };

    doCheck = false;
  };

  manimgx-fonts-cjk = pythonPackages.buildPythonPackage {
    pname = "manimgx-fonts-cjk";
    version = "2026.9.26.post1";
    format = "wheel";

    src = fetchurl {
      url = "https://files.pythonhosted.org/packages/82/a3/7661a1cc0ed7b49420eb07fb9cfbf2430b33c51d080c81d5c761da93bda3/manimgx_fonts_cjk-2026.9.26.post1-py3-none-any.whl";
      sha256 = "05d5584c73877f37427cf0ca8067f5bacea2b596c7be79e8aedd634bb9f2b666";
    };

    doCheck = false;
  };

  manimgx = pythonPackages.buildPythonPackage {
    pname = "manimgx";
    version = "0.1.1";
    format = "wheel";

    src = fetchurl {
      inherit (wheelSpec) url sha256;
    };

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
    doCheck = false;
    pythonImportsCheck = [ "manimgx" ];
  };
in
{
  inherit manimgx manimgx-fonts manimgx-fonts-cjk;
}
