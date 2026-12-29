# Code signing

mio's Windows installer (`mio.msi`) is **not signed**. Windows therefore shows
「Windows によって PC が保護されました」 when it is opened for the first time.

- Source and official downloads: [suzu-works/mio-ime](https://github.com/suzu-works/mio-ime)
  ([Releases](https://github.com/suzu-works/mio-ime/releases)). Nothing else is
  an official download.
- Every installer is built by the public GitHub Actions workflow
  [`windows.yaml`](.github/workflows/windows.yaml) from the commit named in its
  release.
- GitHub shows the SHA-256 of each file on the release page. The updater in mio
  compares it before installing.

mio is based on [Mozkey](https://github.com/koyasi777/mozkey) and
[Mozc](https://github.com/google/mozc). It is a separate project, and is not an
official Google product.
