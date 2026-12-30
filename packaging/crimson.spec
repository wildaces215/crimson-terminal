%{!?crimson_version:%global crimson_version 0.1.3}
Name:           crimson
Version:        %{crimson_version}
Release:        1%{?dist}
Summary:        A small interactive shell written in Blood

License:        MIT
URL:            https://github.com/wildaces215/crimson-terminal
Source0:        crimson
Source1:        crimson.desktop
Source2:        crimson.png
Source3:        LICENSE

ExclusiveArch:  x86_64
Requires:       glibc >= 2.34

%description
crimson is a small interactive shell, written in Blood and drawn in truecolor:
a block-glyph wordmark, a prompt that knows its directory and git branch, and a
status badge under every command. Everything that is not a builtin goes through
sh -c, so pipes, globs, redirects and quoting behave the way the system shell
does, with both streams captured and framed.

The binary is prebuilt and dynamically linked against glibc only; this package
carries it as-is, so it runs on any glibc >= 2.34 with an x86-64-v3 capable CPU.

%prep
# no source tree: Source0 is the compiled ELF produced by the container build

%install
install -Dpm 0755 %{SOURCE0} %{buildroot}%{_bindir}/crimson
install -Dpm 0644 %{SOURCE1} %{buildroot}%{_datadir}/applications/crimson.desktop
install -Dpm 0644 %{SOURCE2} %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/crimson.png
install -Dpm 0644 %{SOURCE3} %{buildroot}%{_licensedir}/%{name}/LICENSE

%files
%{_bindir}/crimson
%{_datadir}/applications/crimson.desktop
%{_datadir}/icons/hicolor/512x512/apps/crimson.png
%license %{_licensedir}/%{name}/LICENSE

%changelog
* Wed Dec 30 2026 wildaces215 <wildaces215@users.noreply.github.com> - 0.1.3-1
- Initial Fedora package: prebuilt ELF, no runtime dependencies beyond glibc.
