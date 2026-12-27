# dde-rpm-installer

Opens RPM files with a double click on the Deepin desktop: shows what a package
is and who signed it, then installs, updates or removes it, one at a time or
several together. It takes the place of the archive manager, or of Discover,
as the program that opens `.rpm` files.

The source is a fork of `deepin-deb-installer`, in
[jhenrique09/dde-rpm-installer](https://github.com/jhenrique09/dde-rpm-installer).
This directory only has the spec, which builds the tag of its version. The
README there explains what the program does and its limits.

* **It installs through `dnf5daemon-server`**, which the package requires.
  Dependencies come from the enabled repositories, polkit asks for the
  password, and `dnf history` lists what was done.
* **It is the default for RPM files** because of the `dde-mimeapps.list` in
  [`aurora-dde-platform`](../aurora-dde-platform), which also recommends this
  package. A program chosen by the user, in `~/.config/mimeapps.list`, wins.
  To choose this one:

  ```shell
  xdg-mime default dde-rpm-installer.desktop application/x-rpm
  ```
* **`%check`** builds a few small packages and tests how they are read. The
  installation needs root and the service, so it is tested by hand in a
  container.
