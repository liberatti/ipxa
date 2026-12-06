%global debug_package %{nil}

%if 0%{?rhel} == 8 || 0%{?rhel} == 9
%global python_bin python3.12
%global python_pkg python3.12
%global pip_pkg python3.12-pip
%else
%global python_bin python3
%global python_pkg python3
%global pip_pkg python3-pip
%endif

Name:           ipxa
Version:        %{?_version:%{_version}}%{!?_version:0.0.0}
Release:        %{?_release:%{_release}}%{!?_release:1}%{?dist}
Summary:        High-Performance Threat Intelligence, GeoIP & RBL Orchestration Platform
License:        Apache-2.0
URL:            https://github.com/liberatti/ipxa
BuildArch:      noarch

Requires:       %{python_pkg}
Requires:       %{pip_pkg}
BuildRequires:  systemd-rpm-macros
%{?systemd_requires}

%description
IPXA is a private-by-design platform for threat intelligence aggregation,
providing IP reputation queries, GeoIP lookups, and orchestration for RBLs
and allowlists.

%prep
# Built directly from workspace sources

%build
# Frontend assets are pre-built in web/dist prior to rpmbuild

%install
rm -rf %{buildroot}
install -d -m 0755 %{buildroot}/opt/ipxa
install -d -m 0755 %{buildroot}/opt/ipxa/static
install -d -m 0755 %{buildroot}/opt/ipxa/templates
install -d -m 0755 %{buildroot}/var/lib/ipxa
install -d -m 0755 %{buildroot}%{_unitdir}

cp -a %{_sourcedir}/*.py %{buildroot}/opt/ipxa/
cp -a %{_sourcedir}/api %{buildroot}/opt/ipxa/
cp -a %{_sourcedir}/config %{buildroot}/opt/ipxa/
cp -a %{_sourcedir}/requirements.txt %{buildroot}/opt/ipxa/
cp -a %{_sourcedir}/web/package.json %{buildroot}/opt/ipxa/
cp -a %{_sourcedir}/web/dist/* %{buildroot}/opt/ipxa/static/
cp -a %{_sourcedir}/web/dist/index.html %{buildroot}/opt/ipxa/templates/
install -m 0644 %{_sourcedir}/packaging/rpm/ipxa.service %{buildroot}%{_unitdir}/ipxa.service

%pre
getent group ipxa >/dev/null || groupadd -r ipxa
getent passwd ipxa >/dev/null || useradd -r -g ipxa -d /opt/ipxa -s /sbin/nologin -c "IPXA service account" ipxa

%post
if [ ! -d /opt/ipxa/venv ]; then
    %{python_bin} -m venv /opt/ipxa/venv
fi
/opt/ipxa/venv/bin/pip install --no-cache-dir -q -r /opt/ipxa/requirements.txt || true
chown -R ipxa:ipxa /var/lib/ipxa
%systemd_post ipxa.service

%preun
%systemd_preun ipxa.service

%postun
%systemd_postun_with_restart ipxa.service

%files
%defattr(-,root,root,-)
/opt/ipxa
%attr(0755,ipxa,ipxa) %dir /var/lib/ipxa
%{_unitdir}/ipxa.service

%changelog
* Sun Dec 06 2026 IPXA Maintainers <admin@local> - 1.0.0-1
- Initial RPM packaging for EL8, EL9, and EL10
