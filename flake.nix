{
  description = "3Blue1Brown style explainer studio with ManimGX, Breeze-TTS-2, and faster-whisper";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
    breeze-tts = {
      url = "github:HoppouAI/Breeze-TTS-2.cpp";
      inputs.nixpkgs.follows = "nixpkgs";
      inputs.flake-utils.follows = "flake-utils";
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      flake-utils,
      breeze-tts,
    }:
    flake-utils.lib.eachSystem
      [
        "x86_64-linux"
        "aarch64-linux"
      ]
      (
        system:
        let
          pkgs = import nixpkgs {
            inherit system;
            config.allowUnfree = true;
          };

          packages = import ./nix/packages.nix {
            inherit pkgs;
            breezeTts = breeze-tts.packages.${system}.breeze-tts;
          };
        in
        {
          inherit packages;

          devShells.default = import ./nix/dev-shell.nix {
            inherit pkgs packages;
          };

          checks = import ./nix/checks.nix {
            inherit self pkgs packages;
          };

          formatter = pkgs.nixfmt;
        }
      );
}
