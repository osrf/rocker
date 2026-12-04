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
import os
import shlex
import tempfile
import unittest
from io import BytesIO as StringIO
from unittest.mock import patch

import pytest

from rocker.ccache_extension import Ccache
from rocker.core import DockerImageGenerator
from rocker.core import docker_build
from rocker.core import list_plugins


class CcacheTest(unittest.TestCase):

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
        self._tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tempdir.cleanup)
        self._home = os.path.join(self._tempdir.name, 'home')
        os.makedirs(self._home)
        # Isolate the defaults from the environment running the tests.
        env_patcher = patch.dict(os.environ, {'HOME': self._home})
        env_patcher.start()
        self.addCleanup(env_patcher.stop)
        for variable in ('CCACHE_DIR', 'XDG_CACHE_HOME'):
            os.environ.pop(variable, None)

    def test_plugin_registered(self):
        plugins = list_plugins()
        self.assertIn('ccache', plugins)
        self.assertIs(plugins['ccache'], Ccache)
        self.assertEqual(Ccache.get_name(), 'ccache')

    def test_register_arguments(self):
        parser = argparse.ArgumentParser()
        Ccache.register_arguments(parser, {})
        args = vars(parser.parse_args([]))
        self.assertFalse(args['ccache'])
        self.assertIsNone(args['ccache_dir'])
        args = vars(parser.parse_args(['--ccache', '--ccache-dir', '/some/dir']))
        self.assertTrue(args['ccache'])
        self.assertEqual(args['ccache_dir'], '/some/dir')
        self.assertTrue(Ccache.check_args_for_activation(args))
        self.assertFalse(Ccache.check_args_for_activation({'ccache': False, 'ccache_dir': '/some/dir'}))

    def test_register_arguments_defaults(self):
        parser = argparse.ArgumentParser()
        Ccache.register_arguments(parser, {'ccache': True, 'ccache_dir': '/default/dir'})
        args = vars(parser.parse_args([]))
        self.assertTrue(args['ccache'])
        self.assertEqual(args['ccache_dir'], '/default/dir')

    def test_host_cache_dir_default(self):
        self.assertEqual(Ccache.get_host_cache_dir({'ccache': True}),
                         os.path.join(self._home, '.cache', 'ccache'))

    def test_host_cache_dir_xdg_cache_home(self):
        os.environ['XDG_CACHE_HOME'] = os.path.join(self._tempdir.name, 'xdg')
        self.assertEqual(Ccache.get_host_cache_dir({'ccache': True}),
                         os.path.join(self._tempdir.name, 'xdg', 'ccache'))

    def test_host_cache_dir_legacy(self):
        legacy_dir = os.path.join(self._home, '.ccache')
        os.makedirs(legacy_dir)
        os.environ['XDG_CACHE_HOME'] = os.path.join(self._tempdir.name, 'xdg')
        self.assertEqual(Ccache.get_host_cache_dir({'ccache': True}), legacy_dir)

    def test_host_cache_dir_environment(self):
        os.makedirs(os.path.join(self._home, '.ccache'))
        os.environ['CCACHE_DIR'] = os.path.join(self._tempdir.name, 'env')
        self.assertEqual(Ccache.get_host_cache_dir({'ccache': True}),
                         os.path.join(self._tempdir.name, 'env'))

    def test_host_cache_dir_argument(self):
        os.environ['CCACHE_DIR'] = os.path.join(self._tempdir.name, 'env')
        self.assertEqual(Ccache.get_host_cache_dir({'ccache': True, 'ccache_dir': '~/cache'}),
                         os.path.join(self._home, 'cache'))
        relative_dir = Ccache.get_host_cache_dir({'ccache': True, 'ccache_dir': 'cache'})
        self.assertEqual(relative_dir, os.path.abspath('cache'))

    def test_docker_args(self):
        cache_dir = os.path.join(self._tempdir.name, 'my cache')
        args = Ccache().get_docker_args({'ccache': True, 'ccache_dir': cache_dir})
        self.assertEqual(shlex.split(args),
                         ['-v', '%s:/ccache' % cache_dir, '-e', 'CCACHE_DIR=/ccache'])

    def test_precondition_creates_cache_dir(self):
        cache_dir = os.path.join(self._tempdir.name, 'a', 'cache')
        p = Ccache()
        p.precondition_environment({'ccache': True, 'ccache_dir': cache_dir})
        self.assertTrue(os.path.isdir(cache_dir))
        # An existing directory is kept.
        p.precondition_environment({'ccache': True, 'ccache_dir': cache_dir})
        self.assertTrue(os.path.isdir(cache_dir))

    def test_validate_environment(self):
        parser = argparse.ArgumentParser()
        p = Ccache()
        with patch.object(parser, 'error') as error:
            p.validate_environment({'ccache': True, 'ccache_dir': self._tempdir.name}, parser)
            p.validate_environment({'ccache': True, 'ccache_dir': os.path.join(self._tempdir.name, 'new')}, parser)
            error.assert_not_called()

        not_a_dir = os.path.join(self._tempdir.name, 'file')
        with open(not_a_dir, 'w'):
            pass
        with patch.object(parser, 'error') as error:
            p.validate_environment({'ccache': True, 'ccache_dir': not_a_dir}, parser)
            error.assert_called_once()
            self.assertIn(not_a_dir, error.call_args[0][0])

    def test_snippet(self):
        p = Ccache()
        snippet = p.get_snippet({'ccache': True})
        self.assertIn('command -v ccache', snippet)
        self.assertIn('apt-get install -y --no-install-recommends ccache', snippet)
        self.assertIn('ENV PATH=/usr/lib/ccache:$PATH', snippet)
        self.assertEqual(p.get_preamble({'ccache': True}), '')
        self.assertEqual(p.get_user_snippet({'ccache': True}), '')

    @pytest.mark.docker
    def test_cache_shared_between_containers(self):
        plugins = list_plugins()
        base_dockerfile = """FROM ubuntu:jammy
RUN apt-get update \\
 && apt-get install -y --no-install-recommends gcc libc6-dev \\
 && rm -rf /var/lib/apt/lists/*
"""
        base_image_id = docker_build(
            fileobj=StringIO(base_dockerfile.encode()),
            nocache=True,
            forcerm=True,
            tag='rocker:ccache_extension_test_base',
        )
        self.assertTrue(base_image_id, 'Base image failed to build')

        cache_dir = os.path.join(self._tempdir.name, 'cache')
        cliargs = {
            'ccache': True,
            'ccache_dir': cache_dir,
            'user': True,
        }
        dig = DockerImageGenerator([plugins['user'](), plugins['ccache']()], cliargs, base_image_id)
        self.assertEqual(dig.build(), 0)

        compile_command = ("bash -c '"
                           "test \"$(command -v cc)\" = /usr/lib/ccache/cc"
                           " && echo \"int main(void) { return 0; }\" > /tmp/main.c"
                           " && cc -c /tmp/main.c -o /tmp/main.o"
                           " && ccache --print-stats > /tmp/stats"
                           " && awk -v want=%d '\\''$1 == \"direct_cache_hit\" { found = 1; hits = $2 }"
                           " END { exit !(found && hits == want) }'\\'' /tmp/stats'")
        # The first container fills the host cache directory ...
        self.assertEqual(dig.run(command=compile_command % 0), 0)
        self.assertTrue(os.path.isdir(cache_dir))
        cached_files = [f for _, _, files in os.walk(cache_dir) for f in files]
        self.assertTrue(cached_files, 'Nothing was written to the host cache directory')
        # ... and a new container gets a cache hit from it.
        self.assertEqual(dig.run(command=compile_command % 1), 0)
        dig.clear_image()
