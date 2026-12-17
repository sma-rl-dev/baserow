"""
Settings module for the reproducible tester-env deployment.

Unlike ``e2e.py`` this module keeps production semantics (``DEBUG`` off, no
test-only template sync shortcut) and only reproduces the deterministic
bootstrap the e2e harness relies on:

* two staff users with fixed credentials, created through the normal
  ``post_migrate`` signal (``dev@baserow.io`` / ``e2e@baserow.io``,
  password ``testpassword``), with ``Settings.instance_id`` pinned to ``1``
  and onboarding tours marked complete so the first login has no wizard;
* no waiting for the (absent) license authority;
* no template application sync, which would create hidden template
  applications and add tens of seconds to every startup.

The database itself comes from a pre-migrated ``pg_restore`` dump, so
``post_migrate`` only has to create the users on first boot.
"""

from django.db.models.signals import post_migrate

from .base import *  # noqa: F403, F401
from .utils import setup_dev_e2e

LICENSE_AUTHORITY_CHECK_TIMEOUT_SECONDS = 0.001

SYNC_TEMPLATES_ON_STARTUP = False
BASEROW_TRIGGER_SYNC_TEMPLATES_AFTER_MIGRATION = False

post_migrate.connect(setup_dev_e2e, dispatch_uid="tester_env_setup_dev_e2e")
