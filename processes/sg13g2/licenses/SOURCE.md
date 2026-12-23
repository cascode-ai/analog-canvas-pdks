# IHP SG13G2 model sources

Model cards, standard cells and the Verilog-A inputs are from the IHP Open PDK revision pinned in the Manifest. The three OSDI modules were built with the Canvas [OpenVAF-Reloaded and ngspice build recipe](https://github.com/cascode-ai/analog-canvas/blob/170d3a4edd6a9e86803eff3634cd19ce98014d21/scripts/build-sg13g2-wasm.sh). The OSDI startup and section adapter preserve the qualified browser layout. Since 1.0.1 every section of the adapter also includes the unmodified `sg13g2_esd.lib`, which has no corners upstream. The hosted image identified by the Profile retains its original adapter without this include.

The original license and component-specific terms accompany the models.
