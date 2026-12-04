# Copyright 2026 Open Source Robotics Foundation

# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import pkgutil
from shlex import quote

from rocker.em import empy_expand
from rocker.extensions import name_to_argument
from rocker.extensions import RockerExtension


class Ccache(RockerExtension):
    """Use ccache inside the container with a compiler cache directory from the host.

    The host cache directory is mounted at CONTAINER_CACHE_DIR and CCACHE_DIR
    points to it, so the cache outlives the container and is shared by every
    container started with this extension. ccache is installed in the image
    if it is missing and its compiler wrappers are put first on the PATH.

    Only share a cache with code that you trust: anything that can write to
    the cache can make later builds use poisoned object files.
    """

    name = 'ccache'
    CONTAINER_CACHE_DIR = '/ccache'

    @classmethod
    def get_name(cls):
        return cls.name

    @staticmethod
    def get_host_cache_dir(cliargs):
        """Return the absolute path of the host cache directory.

        It is --ccache-dir if given, otherwise the directory that ccache uses on
        the host: $CCACHE_DIR, ~/.ccache if it exists, or $XDG_CACHE_HOME/ccache
        (~/.cache/ccache).
        """
        cache_dir = cliargs.get('ccache_dir')
        if not cache_dir:
            cache_dir = os.environ.get('CCACHE_DIR')
        if not cache_dir:
            legacy_dir = os.path.expanduser('~/.ccache')
            if os.path.isdir(legacy_dir):
                cache_dir = legacy_dir
            else:
                xdg_cache_home = os.environ.get('XDG_CACHE_HOME') or os.path.expanduser('~/.cache')
                cache_dir = os.path.join(xdg_cache_home, 'ccache')
        return os.path.abspath(os.path.expanduser(cache_dir))

    def get_snippet(self, cliargs):
        snippet = pkgutil.get_data('rocker', 'templates/%s_snippet.Dockerfile.em' % self.name).decode('utf-8')
        return empy_expand(snippet, {})

    def validate_environment(self, cliargs, parser):
        cache_dir = self.get_host_cache_dir(cliargs)
        if os.path.exists(cache_dir) and not os.path.isdir(cache_dir):
            parser.error('The ccache directory %s exists but is not a directory.' % cache_dir)

    def precondition_environment(self, cliargs):
        # Create the cache directory as the invoking user, otherwise docker
        # creates it owned by root when it mounts it.
        os.makedirs(self.get_host_cache_dir(cliargs), exist_ok=True)

    def get_docker_args(self, cliargs):
        host_cache_dir = self.get_host_cache_dir(cliargs)
        return ' -v {0}:{1} -e CCACHE_DIR={1}'.format(quote(host_cache_dir), self.CONTAINER_CACHE_DIR)

    @staticmethod
    def register_arguments(parser, defaults):
        parser.add_argument(name_to_argument(Ccache.get_name()),
            action='store_true',
            default=defaults.get(Ccache.get_name(), None),
            help='Use ccache in the container with a compiler cache directory shared with the host'
                 ' (see --ccache-dir). Only share a cache with code that you trust.')
        parser.add_argument('--ccache-dir',
            action='store',
            default=defaults.get('ccache_dir', None),
            help='The host directory to use as the compiler cache with --ccache.'
                 ' Default: $CCACHE_DIR, ~/.ccache if it exists, otherwise $XDG_CACHE_HOME/ccache (~/.cache/ccache).'
                 ' It is created if it does not exist.')
