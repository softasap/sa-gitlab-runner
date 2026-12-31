sa-gitlab-runner
================

[![Build Status](https://travis-ci.org/softasap/sa-gitlab-runner.svg?branch=master)](https://travis-ci.org/softasap/sa-gitlab-runner)


Installs [GitLab Runner](https://docs.gitlab.com/runner/) — the gitlab CI
executor — and registers it with your GitLab coordinator.

Since the 2026-12-30 boilerplate migration the role installs the current
supported package `gitlab-runner` from the official
[packages.gitlab.com runner/gitlab-runner repository](https://packages.gitlab.com/runner/gitlab-runner)
(repo-tracked — tracks the current 19.x line; the legacy role installed the
discontinued `gitlab-ci-multi-runner` package, frozen around v11 in 2018).
Alpine Linux is covered by the distro's community-repo package
(`gitlab-runner` + `gitlab-runner-openrc`).

Example of usage:

Simple

```YAML

     - {
         role: "sa-gitlab-runner",
         gitlab_runner_registration_token: 'xxx-yyyy'
       }


```

Advanced

```YAML
vars:
  - custom_config_toml_properties:
roles:  
     - {
         role: "sa-gitlab-runner",
         # GitLab coordinator URL
         gitlab_runner_coordinator_url: 'https://gitlab.com/ci',
         # GitLab registration token
         gitlab_runner_registration_token: 'xxx-yyyy',
         # Runner description
         gitlab_runner_description: 'Some runner desc',
         # Runner executor
         gitlab_runner_executor: 'shell', # docker
         # Default Docker image
         gitlab_runner_docker_image: 'someimage',
         # Runner tags
         gitlab_runner_tags: ['node', 'ruby', 'mysql'],
         
         gitlab_groups: ['docker']
       }
```

Variables
---------

| variable | default | comment |
|---|---|---|
| `gitlab_runner_concurrent` | `{{ ansible_processor_cores }}` | jobs run concurrently, written into `config.toml` |
| `gitlab_runner_coordinator_url` | `https://gitlab.com/ci` | GitLab coordinator URL |
| `gitlab_runner_registration_token` | `''` | registration token; **empty = registration skipped (config-only mode)** |
| `gitlab_runner_description` | `{{ ansible_hostname }}` | runner description used for registration + dedup |
| `gitlab_runner_executor` | `shell` | `shell` or `docker` |
| `gitlab_runner_docker_image` | `''` | default docker image for the docker executor |
| `gitlab_runner_tags` | `[]` | runner tags |
| `gitlab_groups` | `[]` | additional OS groups for the `gitlab-runner` user (e.g. `['docker']`) |
| `gitlab_runner_repo_base` | `https://packages.gitlab.com/runner/gitlab-runner` | repository base (apt + yum) |
| `config_toml_base_properties` | `concurrent` | `lineinfile` key/value pairs applied to `config.toml` |
| `config_toml_extra_properties` | `[]` | same mechanism, for your extra tunables |

Registration semantics
----------------------

The port keeps the legacy logic verbatim, upgraded to the current runner:

* the role registers the runner only when BOTH hold:
  `gitlab_runner_registration_token` is non-empty, and the configured
  `gitlab_runner_description` is not already present in `gitlab-runner list`
  output (idempotent re-entry: re-running does not re-register);
* registration accepts both token kinds — modern `glrt-…` authentication
  tokens are passed via `gitlab-runner register --token`, legacy
  registration tokens keep `--registration-token` (flag picked
  automatically);
* a convenience re-registration script is deployed to
  `/etc/gitlab-runner/register_runner.sh` — run it manually with
  `RUNNER_REGISTRATION_TOKEN=... /etc/gitlab-runner/register_runner.sh`;
* `config.toml` changes (concurrent / extra properties) are applied with
  `lineinfile`; gitlab-runner hot-reloads the config (built-in SIGHUP
  watcher), a service restart fires as a safety net only.

Real registration needs a **live GitLab instance + token** and therefore
cannot be exercised by the molecule lab — molecule proves the
*unregistered* path end-to-end: package installed, service active + enabled
(across a restart), `gitlab-runner list`/`verify` returning their documented
no-runner states, and `config.toml` rendering. Nothing is faked: with no
token the role stays in config-only mode.

Docker executor note
--------------------

When `gitlab_runner_executor: 'docker'` the role additionally renders
`/etc/docker/daemon.json` (tcp://127.0.0.1:2375 + unix socket — note this
*overwrites* any existing docker config), drops a `docker.service` systemd
override and adds a `127.0.0.1 docker` hosts alias, restarting docker via
handler. With any other executor none of these steps run (the pre-migration
role applied them to every host; that side effect is now opt-in).

Platform matrix
---------------

* Debian / Ubuntu: official `runner/gitlab-runner` apt repo (keyring at
  `/etc/apt/keyrings`, signed-by; noble + trixie suites live-verified
  2026-12-30, latest 19.7.0-1).
* EL 9 (Rocky): official `runner_gitlab-runner` yum repo with the official
  three signing keys (the main packagecloud key + the re-issued
  `49F16C5CC3A0F81F` / `4C80FB51394521E9` runner keys — older single-key
  installs fail metadata verification with EXPKEYSIG).
* Alpine: distro community-repo `gitlab-runner` + `gitlab-runner-openrc`
  (distro-tracked; e.g. v3.19 ships 16.6.1). The alpine daemon runs as the
  `gitlab-runner` user, so the role hands `config.toml` ownership to that
  user there.

Usage with ansible galaxy workflow
----------------------------------

If you installed the `sa-gitlab-runner` role using the command


`
   ansible-galaxy install softasap.sa_gitlab_runner
`

the role will be available in the folder `library/softasap.sa_gitlab_runner`
Please adjust the path accordingly.

```YAML

     - {
         role: "softasap.sa_gitlab_runner"
       }

```

Migration notes (2026-12-30 boilerplate port)
---------------------------------------------

Content deliberately dropped, none of it silently:

* the discontinued `gitlab-ci-multi-runner` packages.gitlab.com repo and
  package (superseded by the current `gitlab-runner` repo above);
* the legacy prebuilt-helper-image generation (`mk-prebuilt-images-fix.sh`,
  cdebootstrap flow against `/usr/lib/gitlab-runner` assets) — modern
  runner packages no longer ship those assets (verified against the
  19.7.0-1 deb contents); helper images are pulled from the registry by
  current runners;
* `.travis.yml` and the `tests/Dockerfile.*` Travis harness (replaced by
  molecule docker scenario + GitHub Actions CI);
* `apt-transport-https` / `pygpgme` / `yum-utils` legacy repo-tooling deps
  (modern apt/dnf handle https repos and signatures natively);
* the `uri`-based download of the yum repo config (replaced by
  `yum_repository` with the official repo parameters, gpg checks ON —
  the legacy repo disabled them).

Testing
-------

* local libvirt: `make molecule-libvirt` (ubuntu2404 / debian13 / rocky9 /
  alpine319);
* docker (CI): `make molecule-docker` (ubuntu2404 + ubuntu2604 containers).



Copyright and license
---------------------

Original code ideas - MIT copyright via  https://github.com/haroldb/ansible-gitlab-runner

Code is dual licensed under the [BSD 3 clause] (https://opensource.org/licenses/BSD-3-Clause) and the [MIT License] (http://opensource.org/licenses/MIT). Choose the one that suits you best.

Reach us:

Subscribe for roles updates at [FB] (https://www.facebook.com/SoftAsap/)

Join gitter discussion channel at [Gitter](https://gitter.im/softasap)

Discover other roles at  http://www.softasap.com/roles/registry_generated.html

visit our blog at http://www.softasap.com/blog/archive.html 
