# Remix parts (experimental)

Swap a fighter's arcade part meshes for the ones from Virtua Fighter Remix (PC), under the game's own matrices.

    python3 tools/remix/remix_pack.py VirtuaFighterRemix.iso maincpu.bin polygons.bin akira.m1
    VF_REMIX=akira.m1 ./vf1-recomp ...

`maincpu.bin`/`polygons.bin` are the regions built from the arcade ROM set (as tools/romset.py). Remix vertices are
16.16 fixed point: /65536 gives arcade units, same axes and origin (bounding boxes match within ~0.03).
Only Akira so far; the Remix part per arcade model (record offset) is in `AKIRA`. Hands (pose tables) and the
unmatched Remix parts are left to the arcade. Flat colour for now: textures need UVs in quad_t and a textured filler.
