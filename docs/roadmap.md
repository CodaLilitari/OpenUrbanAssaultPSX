# Roadmap

What Andrei asked for on 22 December 2026: a public repository for research and recompilation of the PlayStation prototype, along the lines of the other "Open" projects. The order below is a proposal, not his plan.

1. **Know what is on the discs.** Done for the arenas and the rules of both modes. Pictures, sounds, films and models are read too, and most of them turned out to be the PC's ([what is new](new-on-psx.md)). Open: whether the campaign's enemies differ from the PC's, and the formats of terrain and textures.
2. **Run every build.** Eleven of thirteen get into the game. `mar11` stops at a fault of its own. `jun15` waits for its memory card.
3. **Take the libraries off the models.** As in OpenMKSF: Sony's library calls land in native code, one family after the other, each compared with the original. psyq-recomp has the replacements; what is missing here is the glue that names each library function in each build. `may14` is the build to start with.
4. **Play it well.** The player front end can already draw at a higher resolution. Wider pictures, better controls for mouse and keyboard, and picture packs come after step 3.
5. **Bring things over to the PC engine.** Capture the Flag, Deathmatch and the arenas are in OpenNeoUA-CTF.
