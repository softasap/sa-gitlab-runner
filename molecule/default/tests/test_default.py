import os

import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']).get_hosts('all')


def test_hosts_file(host):
    f = host.file('/etc/hosts')

    assert f.exists
    assert f.user == 'root'
    assert f.group == 'root'


def test_gitlab_runner_binary(host):
    gr = host.run('gitlab-runner --version')
    assert gr.rc == 0
    assert 'Version:' in gr.stdout


def test_config_toml(host):
    f = host.file('/etc/gitlab-runner/config.toml')
    assert f.exists
    assert 'concurrent' in f.content_string
