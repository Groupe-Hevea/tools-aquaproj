# tools-aquaproj

Tools - aquaproj/aqua - Repository gestion de configuration des registries aqua pour différents profils

## What's aqua?

aqua is a Declarative CLI Version Manager written in Go.

https://aquaproj.github.io/

## GitHub Access Token is required

Please set your GitHub Access Token as the environment variable `GITHUB_TOKEN` or `AQUA_GITHUB_TOKEN`.

### Use as Global Configuration

About Global Configuration, please see the document.

- https://aquaproj.github.io/docs/tutorial/global-config
- https://aquaproj.github.io/docs/guides/team-config

Checkout this repository and set the environment variable `AQUA_GLOBAL_CONFIG`.

```console
$ git checkout https://github.com/<REPO_OWNER>/<REPO_NAME>
## Pour l'ensemble des collaborateurs :
$ export AQUA_GLOBAL_CONFIG=$PWD/<REPO_NAME>/aqua-all.yaml:$AQUA_GLOBAL_CONFIG
```

## Ajouter un outil

Un fichier par paquet dans `aqua-config/packages/` (extension `.yaml`, nommé d'après le dépôt de l'outil), importé par `aqua-config/all.yaml` via `import_dir` :

```yaml
packages:
  - name: jdx/fnox@v1.42.1
```

Puis générer ses empreintes et les commiter avec le paquet :

```console
$ AQUA_CONFIG=aqua-config/all.yaml aqua update-checksum -prune
```

## Sécurité

- **Empreintes** : aqua refuse tout binaire absent de `aqua-config/aqua-checksums.json` ou dont l'empreinte diffère.
- **Quarantaine** : Renovate attend 7 jours après la publication d'une version avant de la proposer.
- **Tests** : chaque pull request télécharge et vérifie réellement tous les outils sur Linux x64 et ARM, seules plateformes des utilisateurs (WSL et VM de dev).
- **Failles connues** : chaque jour, le workflow `advisories` tient à jour une issue listant les versions distribuées touchées. Quand la version corrigée est publiée, il ouvre une pull request qui la propose sans attendre la quarantaine : elle n'est fusionnée qu'après une approbation humaine et des tests verts.

## LICENSE

[MIT](LICENSE)
