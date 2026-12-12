# Publicar en Flathub

1. Publica la versión (tag `v0.10.0`) y mira su commit:
   `git ls-remote https://github.com/ronnypro1/nochebeat refs/tags/v0.10.0`
2. En `io.github.ronnypro1.NocheBeat.yml` cambia `REEMPLAZAR_CON_EL_COMMIT_DE_v0.10.0` por ese commit.
3. Haz fork de https://github.com/flathub/flathub (desmarca "Copy the master branch only"), clónalo con
   `--branch=new-pr`, crea una rama nueva desde ahí, copia SOLO este manifiesto y abre el PR
   contra la rama `new-pr` con el título `Add io.github.ronnypro1.NocheBeat`.
4. Un revisor lo mira. Con `/flathub build` en un comentario se prueba la compilación.
