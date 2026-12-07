# Umzug nach slothmade/Youtube-shorts

In einer neuen Claude-Code-Sitzung mit dem Repository **Youtube-shorts** ausführen
(im Wurzelordner des Repositories):

```bash
git fetch https://github.com/slothmade/craft-updater.git ccr-5e354610-otlfqp
git checkout FETCH_HEAD -- shorts-pipeline
git mv shorts-pipeline/* shorts-pipeline/.gitignore . 2>/dev/null || (cp -r shorts-pipeline/. . && rm -r shorts-pipeline)
git add -A && git commit -m "Shorts-Pipeline aus craft-updater übernommen"
./setup.sh && python3 make_short.py build-all
```

Danach in craft-updater den Arbeitszweig `ccr-5e354610-otlfqp` löschen
(dort liegt nur die Pipeline, kein anderer Code).
