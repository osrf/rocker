# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.

import argparse
import em
import getpass
import os
import unittest
from pathlib import Path
import pwd
import pytest
from io import BytesIO as StringIO
import grp
from unittest.mock import MagicMock, patch


from rocker.core import DockerImageGenerator
from rocker.core import docker_build
from rocker.core import list_plugins
from rocker.extensions import name_to_argument


def plugin_load_parser_correctly(plugin):
    """A helper function to test that the plugins at least
    register an option for their own name."""
    parser = argparse.ArgumentParser(description='test_parser')
    plugin.register_arguments(parser, {})
    argument_name = name_to_argument(plugin.get_name())
    for action in parser._actions:
        option_strings = getattr(action, 'option_strings', [])
        if argument_name in option_strings:
            return True
    return False


class ExtensionsTest(unittest.TestCase):
    def test_name_to_argument(self):
        self.assertEqual(name_to_argument('asdf'), '--asdf')
        self.assertEqual(name_to_argument('as_df'), '--as-df')
        self.assertEqual(name_to_argument('as-df'), '--as-df')


class DetachExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    def test_detach_extension(self):
        plugins = list_plugins()
        detach_plugin = plugins['detach']
        self.assertEqual(detach_plugin.get_name(), 'detach')

        p = detach_plugin()
        self.assertTrue(plugin_load_parser_correctly(detach_plugin))

        mock_cliargs = {'detach': True}
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--detach' in args)
        
        mock_cliargs = {'detach': False}
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--detach' not in args)
        
        mock_cliargs = {}
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--detach' not in args)


class DevicesExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    def test_devices_extension(self):
        plugins = list_plugins()
        devices_plugin = plugins['devices']
        self.assertEqual(devices_plugin.get_name(), 'devices')

        p = devices_plugin()
        self.assertTrue(plugin_load_parser_correctly(devices_plugin))
        
        mock_cliargs = {'devices': ['/dev/random']}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--device /dev/random' in args)

        # Check case for invalid device
        mock_cliargs = {'devices': ['/dev/does_not_exist']}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertFalse('--device' in args)


class HomeExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    def test_home_extension(self):
        plugins = list_plugins()
        home_plugin = plugins['home']
        self.assertEqual(home_plugin.get_name(), 'home')

        p = home_plugin()
        self.assertTrue(plugin_load_parser_correctly(home_plugin))
        
        mock_cliargs = {}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('-v %s:%s' % (Path.home(), Path.home()) in args)


class IpcExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    @pytest.mark.docker
    def test_ipc_extension(self):
        plugins = list_plugins()
        ipc_plugin = plugins['ipc']
        self.assertEqual(ipc_plugin.get_name(), 'ipc')

        p = ipc_plugin()
        self.assertTrue(plugin_load_parser_correctly(ipc_plugin))
        
        mock_cliargs = {'ipc': 'none'}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--ipc none' in args)

        mock_cliargs = {'ipc': 'host'}
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--ipc host' in args)


class NetworkExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    @pytest.mark.docker
    def test_network_extension(self):
        plugins = list_plugins()
        network_plugin = plugins['network']
        self.assertEqual(network_plugin.get_name(), 'network')

        p = network_plugin()
        self.assertTrue(plugin_load_parser_correctly(network_plugin))
        
        mock_cliargs = {'network': 'none'}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--network none' in args)

        mock_cliargs = {'network': 'host'}
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--network host' in args)

class ExposeExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    @pytest.mark.docker
    def test_expose_extension(self):
        plugins = list_plugins()
        expose_plugin = plugins['expose']
        self.assertEqual(expose_plugin.get_name(), 'expose')

        p = expose_plugin()
        self.assertTrue(plugin_load_parser_correctly(expose_plugin))

        mock_cliargs = {}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertNotIn('--expose', args)

        mock_cliargs = {'expose': ['80', '8080']}
        args = p.get_docker_args(mock_cliargs)
        self.assertIn('--expose 80', args)
        self.assertIn('--expose 8080', args)

class PortExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    @pytest.mark.docker
    def test_port_extension(self):
        plugins = list_plugins()
        port_plugin = plugins['port']
        self.assertEqual(port_plugin.get_name(), 'port')

        p = port_plugin()
        self.assertTrue(plugin_load_parser_correctly(port_plugin))

        mock_cliargs = {}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertNotIn('-p', args)

        mock_cliargs = {'port': ['80:8080', '81:8081']}
        args = p.get_docker_args(mock_cliargs)
        self.assertIn('-p 80:8080', args)
        self.assertIn('-p 81:8081', args)

class NameExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    def test_name_extension(self):
        plugins = list_plugins()
        name_plugin = plugins['name']
        self.assertEqual(name_plugin.get_name(), 'name')

        p = name_plugin()
        self.assertTrue(plugin_load_parser_correctly(name_plugin))

        mock_cliargs = {'name': 'none'}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--name none' in args)

        mock_cliargs = {'name': 'docker_name'}
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--name docker_name' in args)

class HostnameExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    def test_name_extension(self):
        plugins = list_plugins()
        name_plugin = plugins['hostname']
        self.assertEqual(name_plugin.get_name(), 'hostname')

        p = name_plugin()
        self.assertTrue(plugin_load_parser_correctly(name_plugin))

        mock_cliargs = {'hostname': 'none'}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--hostname none' in args)

        mock_cliargs = {'hostname': 'docker-hostname'}
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--hostname docker-hostname' in args)


class PrivilegedExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    def test_privileged_extension(self):
        plugins = list_plugins()
        print(plugins)
        privileged_plugin = plugins['privileged']
        self.assertEqual(privileged_plugin.get_name(), 'privileged')

        p = privileged_plugin()
        self.assertTrue(plugin_load_parser_correctly(privileged_plugin))

        mock_cliargs = {'privileged': True}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertTrue('--privileged' in args)


class UserExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    def test_user_extension(self):
        plugins = list_plugins()
        user_plugin = plugins['user']
        self.assertEqual(user_plugin.get_name(), 'user')

        p = user_plugin()
        self.assertTrue(plugin_load_parser_correctly(user_plugin))

        env_subs = p.get_environment_subs()
        self.assertEqual(env_subs['gid'], os.getgid())
        self.assertEqual(env_subs['uid'], os.getuid())
        self.assertEqual(env_subs['name'],  getpass.getuser())
        self.assertEqual(env_subs['dir'],  str(Path.home()))
        self.assertEqual(env_subs['gecos'],  pwd.getpwuid(os.getuid()).pw_gecos)
        self.assertEqual(env_subs['shell'],  pwd.getpwuid(os.getuid()).pw_shell)

        mock_cliargs = {}
        snippet = p.get_snippet(mock_cliargs).splitlines()

        uid_line = [l for l in snippet if '--uid' in l][0]
        self.assertTrue(str(os.getuid()) in uid_line)

        self.assertEqual(p.get_preamble(mock_cliargs), '')
        self.assertEqual(p.get_docker_args(mock_cliargs), '')

        self.assertTrue('mkhomedir_helper' in p.get_snippet(mock_cliargs))
        home_active_cliargs = mock_cliargs
        home_active_cliargs['home'] = True
        self.assertFalse('mkhomedir_helper' in p.get_snippet(home_active_cliargs))

        # Test user_preserve_groups with mocked groups (user IS a member)
        user_override_active_cliargs = mock_cliargs
        user_override_active_cliargs['user_preserve_groups'] = []
        mock_group_with_user = grp.struct_group(('testgroup', 'x', 1234, [env_subs['name']]))
        with patch('rocker.extensions.grp.getgrall', return_value=[mock_group_with_user]):
            snippet_result = p.get_snippet(user_override_active_cliargs)
            self.assertTrue('usermod -aG' in snippet_result)

        # Test user_preserve_groups with mocked groups (user is NOT a member)
        mock_group_without_user = grp.struct_group(('othergroup', 'x', 5678, ['someotheruser']))
        with patch('rocker.extensions.grp.getgrall', return_value=[mock_group_without_user]):
            snippet_result = p.get_snippet(user_override_active_cliargs)
            self.assertFalse('usermod -aG' in snippet_result)

        # Test explicit group list
        user_override_active_cliargs = mock_cliargs
        user_override_active_cliargs['user_preserve_groups'] = ['cdrom', 'audio']
        mock_explicit_groups = [
            grp.struct_group(('cdrom', 'x', 24, [])),
            grp.struct_group(('audio', 'x', 29, [])),
        ]
        with patch('rocker.extensions.grp.getgrall', return_value=mock_explicit_groups):
            snippet_result = p.get_snippet(user_override_active_cliargs)
            self.assertTrue('cdrom' in snippet_result)
            self.assertTrue('audio' in snippet_result)

        # Test permissive mode with mocked groups (user IS a member)
        user_override_active_cliargs = mock_cliargs
        user_override_active_cliargs['user_preserve_groups'] = []
        user_override_active_cliargs['user_preserve_groups_permissive'] = True
        with patch('rocker.extensions.grp.getgrall', return_value=[mock_group_with_user]):
            snippet_result = p.get_snippet(user_override_active_cliargs)
            self.assertTrue('usermod -aG' in snippet_result)
            self.assertTrue('user-preserve-group-permissive Enabled' in snippet_result)

        # Test permissive mode with mocked groups (user is NOT a member)
        with patch('rocker.extensions.grp.getgrall', return_value=[mock_group_without_user]):
            snippet_result = p.get_snippet(user_override_active_cliargs)
            self.assertFalse('usermod -aG' in snippet_result)
            self.assertFalse('user-preserve-group-permissive Enabled' in snippet_result)

        user_override_active_cliargs['user_override_name'] = 'testusername'
        snippet_result = p.get_snippet(user_override_active_cliargs)
        self.assertTrue('WORKDIR /home/testusername' in snippet_result)
        self.assertTrue('userdel -r' in snippet_result)

        user_override_active_cliargs['user_override_home'] = '/home/otherdirectory'
        snippet_result = p.get_snippet(user_override_active_cliargs)
        self.assertFalse('WORKDIR /home/testusername' in snippet_result)
        self.assertTrue('WORKDIR /home/otherdirectory' in snippet_result)

        user_override_active_cliargs['user_preserve_home'] = True
        snippet_result = p.get_snippet(user_override_active_cliargs)
        self.assertFalse('userdel -r' in snippet_result)

        snippet_result = p.get_snippet(user_override_active_cliargs)
        self.assertTrue(('-s ' + pwd.getpwuid(os.getuid()).pw_shell) in snippet_result)

        user_override_active_cliargs['user_override_shell'] = 'testshell'
        snippet_result = p.get_snippet(user_override_active_cliargs)
        self.assertTrue('-s testshell' in snippet_result)

        user_override_active_cliargs['user_override_shell'] = ''
        snippet_result = p.get_snippet(user_override_active_cliargs)
        self.assertFalse('-s' in snippet_result)

    @pytest.mark.docker
    def test_user_collisions(self):
        plugins = list_plugins()
        user_plugin = plugins['user']
        self.assertEqual(user_plugin.get_name(), 'user')

        uid = os.getuid()+1
        COLLIDING_UID_DOCKERFILE = f"""FROM ubuntu:jammy
RUN useradd test -u{uid}

"""
        iof = StringIO(COLLIDING_UID_DOCKERFILE.encode())
        image_id = docker_build(
            fileobj=iof,
            #output_callback=output_callback,
            nocache=True,
            forcerm=True,
            tag="rocker:" + f"user_extension_test_uid_collision"
        )
        print(f'Image id is {image_id}')
        self.assertTrue(image_id, f"Image failed to build >>>{COLLIDING_UID_DOCKERFILE}<<<")

        # Test Colliding UID but not name
        build_args = {
            'user': True,
            'user_override_name': 'test2',
            'user_preserve_home': True,
            # 'command': 'ls -l && touch /home/test2/home_directory_access_verification',
            'command': 'touch /home/test2/testwrite',
        } 
        dig = DockerImageGenerator([user_plugin()], build_args, image_id)
        exit_code = dig.build(**build_args)
        self.assertTrue(exit_code == 0, f"Build failed with exit code {exit_code}")
        run_exit_code = dig.run(**build_args)
        self.assertTrue(run_exit_code == 0, f"Run failed with exit code {run_exit_code}")
        dig.clear_image()


        # Test colliding UID and name
        build_args['user_override_name'] = 'test'
        build_args['command'] = 'touch /home/test/testwrite'
        dig = DockerImageGenerator([user_plugin()], build_args, image_id)
        exit_code = dig.build(**build_args)
        self.assertTrue(exit_code == 0, f"Build failed with exit code {exit_code}")
        run_exit_code = dig.run(**build_args)
        self.assertTrue(run_exit_code == 0, f"Run failed with exit code {run_exit_code}")
        dig.clear_image()


class PulseExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    def test_pulse_extension(self):
        plugins = list_plugins()
        pulse_plugin = plugins['pulse']
        self.assertEqual(pulse_plugin.get_name(), 'pulse')

        p = pulse_plugin()
        self.assertTrue(plugin_load_parser_correctly(pulse_plugin))
        
        mock_cliargs = {}
        mock_audio_group = MagicMock(gr_gid=29)

        with patch('rocker.extensions.grp.getgrnam', return_value=mock_audio_group), \
             patch('rocker.extensions.os.getuid', return_value=1234), \
             patch.dict(os.environ, {'XDG_RUNTIME_DIR': '/run/user/1234'}):
            snippet = p.get_snippet(mock_cliargs)
            docker_args = p.get_docker_args(mock_cliargs)
        #first line
        self.assertIn('RUN mkdir -p /etc/pulse', snippet)
        self.assertIn('default-server = unix:/run/user/1234/pulse/native', snippet)
        self.assertIn('autospawn = no', snippet)
        self.assertIn('daemon-binary = /bin/true', snippet)
        #last line
        self.assertIn('> /etc/pulse/client.conf', snippet)
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        self.assertIn('-v /run/user/1234/pulse:/run/user/1234/pulse --device /dev/snd ', docker_args)
        self.assertIn(' -e PULSE_SERVER=unix:/run/user/1234/pulse/native -v /run/user/1234/pulse/native:/run/user/1234/pulse/native --group-add 29 ', docker_args)

    def test_pulse_validate_environment_with_audio_group(self):
        p = list_plugins()['pulse']()
        mock_parser = MagicMock()
        with patch('rocker.extensions.grp.getgrnam', return_value=MagicMock(gr_gid=29)), \
             patch.dict(os.environ, {'XDG_RUNTIME_DIR': '/run/user/1000'}):
            p.validate_environment({'pulse': True}, mock_parser)
        mock_parser.error.assert_not_called()

    def test_pulse_validate_environment_without_audio_group(self):
        p = list_plugins()['pulse']()
        mock_parser = MagicMock()
        with patch('rocker.extensions.grp.getgrnam', side_effect=KeyError("getgrnam(): name not found: 'audio'")), \
             patch.dict(os.environ, {'XDG_RUNTIME_DIR': '/run/user/1000'}):
            p.validate_environment({'pulse': True}, mock_parser)
        mock_parser.error.assert_called_once()
        error_msg = mock_parser.error.call_args[0][0]
        self.assertIn('--pulse', error_msg)
        self.assertIn("'audio' group", error_msg)

    def test_pulse_validate_environment_without_xdg_runtime_dir(self):
        p = list_plugins()['pulse']()
        mock_parser = MagicMock()
        with patch('rocker.extensions.grp.getgrnam', return_value=MagicMock(gr_gid=29)), \
             patch.dict(os.environ):
            os.environ.pop('XDG_RUNTIME_DIR', None)
            p.validate_environment({'pulse': True}, mock_parser)
        mock_parser.error.assert_called_once()
        error_msg = mock_parser.error.call_args[0][0]
        self.assertIn('--pulse', error_msg)
        self.assertIn('XDG_RUNTIME_DIR', error_msg)
        self.assertIn('sudo', error_msg)

    def test_pulse_validate_environment_not_requested(self):
        p = list_plugins()['pulse']()
        mock_parser = MagicMock()
        with patch('rocker.extensions.grp.getgrnam', side_effect=KeyError('audio')), \
             patch.dict(os.environ):
            os.environ.pop('XDG_RUNTIME_DIR', None)
            p.validate_environment({}, mock_parser)
        mock_parser.error.assert_not_called()

EXPECTED_DEV_HELPERS_SNIPPET = """# workspace development helpers
RUN apt-get update \\
 && apt-get install -y \\
    byobu \\
    emacs \\
 && apt-get clean
"""

class DevHelpersExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    def test_pulse_extension(self):
        plugins = list_plugins()
        dev_helper_plugin = plugins['dev_helpers']
        self.assertEqual(dev_helper_plugin.get_name(), 'dev_helpers')

        p = dev_helper_plugin()
        self.assertTrue(plugin_load_parser_correctly(dev_helper_plugin))
        
        mock_cliargs = {}

        self.assertEqual(p.get_snippet(mock_cliargs), EXPECTED_DEV_HELPERS_SNIPPET)
        self.assertEqual(p.get_preamble(mock_cliargs), '')


class EnvExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    def test_env_extension(self):
        plugins = list_plugins()
        env_plugin = plugins['env']
        self.assertEqual(env_plugin.get_name(), 'env')

        p = env_plugin()
        self.assertTrue(plugin_load_parser_correctly(env_plugin))
        
        mock_cliargs = {'env': [['ENVVARNAME=envvar_value', 'ENV2=val2'], ['ENV3=val3']]}

        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        self.assertEqual(p.get_docker_args(mock_cliargs), ' -e ENVVARNAME=envvar_value -e ENV2=val2 -e ENV3=val3')

    def test_env_file_extension(self):
        plugins = list_plugins()
        env_plugin = plugins['env']
        self.assertEqual(env_plugin.get_name(), 'env')

        p = env_plugin()
        self.assertTrue(plugin_load_parser_correctly(env_plugin))
        
        mock_cliargs = {'env_file': [['foo'], ['bar']]}

        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        self.assertEqual(p.get_docker_args(mock_cliargs), ' --env-file foo --env-file bar')


class GroupAddExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    @pytest.mark.docker
    def test_group_add_extension(self):
        plugins = list_plugins()
        group_add_plugin = plugins['group_add']
        self.assertEqual(group_add_plugin.get_name(), 'group_add')

        p = group_add_plugin()
        self.assertTrue(plugin_load_parser_correctly(group_add_plugin))

        mock_cliargs = {}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertNotIn('--group_add', args)

        mock_cliargs = {'group_add': ['sudo', 'docker']}
        args = p.get_docker_args(mock_cliargs)
        self.assertIn('--group-add sudo', args)
        self.assertIn('--group-add docker', args)

class ShmSizeExtensionTest(unittest.TestCase):

    def setUp(self):
        # Work around interference between empy Interpreter
        # stdout proxy and test runner. empy installs a proxy on stdout
        # to be able to capture the information.
        # And the test runner creates a new stdout object for each test.
        # This breaks empy as it assumes that the proxy has persistent
        # between instances of the Interpreter class
        # empy will error with the exception
        # "em.Error: interpreter stdout proxy lost"
        em.Interpreter._wasProxyInstalled = False

    @pytest.mark.docker
    def test_shm_size_extension(self):
        plugins = list_plugins()
        shm_size_plugin = plugins['shm_size']
        self.assertEqual(shm_size_plugin.get_name(), 'shm_size')

        p = shm_size_plugin()
        self.assertTrue(plugin_load_parser_correctly(shm_size_plugin))

        mock_cliargs = {}
        self.assertEqual(p.get_snippet(mock_cliargs), '')
        self.assertEqual(p.get_preamble(mock_cliargs), '')
        args = p.get_docker_args(mock_cliargs)
        self.assertNotIn('--shm-size', args)

        mock_cliargs = {'shm_size': '12g'}
        args = p.get_docker_args(mock_cliargs)
        self.assertIn('--shm-size 12g', args)

        # Test build args
        mock_cliargs = {'shm_size_build': '2g'}
        build_args = p.get_build_args(mock_cliargs)
        self.assertEqual(build_args, {'shm_size': '2g'})
