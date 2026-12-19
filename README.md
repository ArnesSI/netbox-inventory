# NetBox Inventory Plugin

A [Netbox](https://github.com/netbox-community/netbox) plugin for hardware inventory.

## Features

Keep track of your hardware, whether it is installed or in storage. You can
define assets that represent hardware that can be used as a device, module, inventory item or rack in NetBox.

Each asset can have a storage location defined, when not in use. You can assign
an asset to a device, module, inventory item or rack. The plugin can keep serial
number and asset tag between asset and device, module, inventory item or rack in
sync if enabled in settings.

On Site and Location detail views there is a new tab Assets that can show assets
that are stored or installed at that location or both. Rack details view also has
a tab for installed Assets. This provides a unified view of all assets at a given
location.

To properly support inventory items (that are used in NetBox to model SFP and
similar modules) the plugin defines inventory item types that are equivalent to
device types and module types. 

Inventory item types can be assigned into inventory item groups. On a group detail
view you have an overview of the number of contained assets broken down by asset
status or inventory item type and status. This way you can quickly see how many
of a certain type of hardware you still have spare.

Inventory item groups can be nested, so you can for example model all pluggables
as one top-level group with child groups for SFP+ modules, SFP28 modules and so
on.

### Bulk add asset tag generator

When creating multiple assets via **Assets > Add multiple**, you can now generate
`asset_tag` values from a pattern.

* Use the **Asset tag pattern** field (for example: `ASSET-[1-3]`).
* The pattern must expand to the same number of values as **count**.
* If no pattern is provided, bulk add behaves as before and creates assets without
  generated asset tags.

> [!NOTE]
> Pattern expansion follows NetBox's alphanumeric expansion behavior.
> Example: `ASSET-[001-003]` expands to `ASSET-1`, `ASSET-2`, `ASSET-3`.

### Automatic management of asset status

Each asset has a status attribute that can indicate use of the asset. These
statuses can be set as needed by each NetBox installation.

Two statuses can have a special meaning. One to indicate asset is in storage and one
to indicate asset is in use.

netbox_inventory can automatically set status to the value specified in
`used_status_name` configuration item when an asset is assigned to a device, module,
inventory item or rack.

When you remove an asset from device, module, inventory item or rack the plugin will
set asset status to `stored_status_name` configuration item.

To disable automatically changing status, set these two config parameters to `None`.

### Prevent unwanted changes for tagged assets

Past versions of netbox-inventory contained functionality to prevent users 
from making changes to assets that had a specific tag applied. The idea is 
that an external system uses some assets stored in netbox-inventory, and you 
want to prevent accidental changes to data directly in the NetBox web 
interface. Only that external system should modify the data.

This functionality was removed in netbox-inventory 2.5.1 and newer. The same 
function can be achieved using NetBox's [Custom Validation rules](https://netboxlabs.com/docs/netbox/customization/custom-validation).

Here is an example that prevents changing `serial` and `asset_tag` fields for 
assets that have the `no-edit` tag applied. Deletion of these assets is also 
prevented. Restrictions apply only to web interface changes. Deletions and 
modifications via API are possible.

<details>
<summary>Asset validator example</summary>

```py
from extras.validators import CustomValidator
from utilities.data import shallow_compare_dict


class TagEditProtector(CustomValidator):
    def __init__(self, protection_tag, protected_fields=None):
        super().__init__(validation_rules=None)
        self.protection_tag = protection_tag
        self.protected_fields = protected_fields

    def validate(self, instance, request):
        # permit changes via API
        if request and request.path.startswith('/api/'):
            return
        # permit changes via import
        if request and '/import/' in request.path:
            return
        # see ChangeLoggingMixin.snapshot()
        exclude = [
            'last_updated',
        ]
        if not instance.pk:
            # creating new object
            return
        if self.protection_tag not in instance.tags.all().values_list('slug', flat=True):
            # if not tagged with protection_tag, no limitations
            return
        fail_msg = f'Cannot change {instance}. Protected by tag {self.protection_tag}'
        violation = None
        if not self.protected_fields:
            # consider all fields protected
            violation = fail_msg
        else:
            # Get fields that were changed
            prechange_data = instance._prechange_snapshot
            postchange_data = instance.serialize_object(exclude=exclude)
            diff = shallow_compare_dict(prechange_data, postchange_data)
            violated_fields = set(diff.keys()).intersection(self.protected_fields)
            if violated_fields:
                violation = dict(map(lambda f: (f, fail_msg), violated_fields))
        if violation:
            self.fail(violation)


class TagDeleteProtector(CustomValidator):
    def __init__(self, protection_tag):
        super().__init__(validation_rules=None)
        self.protection_tag = protection_tag

    def validate(self, instance, request):
        if request and request.path.startswith('/api/'):
            return
        if self.protection_tag not in instance.tags.all().values_list('slug', flat=True):
            # if not tagged with protection_tag, no limitations
            return
        self.fail(f'Cannot delete {instance}. Protected by tag {self.protection_tag}')


CUSTOM_VALIDATORS = {
    'netbox_inventory.asset': [
        TagEditProtector('no-edit', ('serial', 'asset_tag')),
    ],
}

PROTECTION_RULES = {
    'netbox_inventory.asset': [
        TagDeleteProtector('no-edit'),
    ]
}
```
</details>

Place the above code snippet into your NetBox configuration file and restart 
the NetBox web and worker processes.

You can of course modify the above example to suit your needs.

### Audit

Audit flows can be defined to audit the inventory on site. This feature is not limited
to assets, it can be used to audit any object managed in NetBox.

* **Audit Flow Pages** allow the definition of user views that list specific NetBox
  objects. These can be filtered by object type and field values.
* **Audit Flows** group multiple Audit Flow Pages into a single flow. A flow can be
  initiated from a location type object (`Site`, `Location` or `Rack`) using the
  **[Audit]** button on its detail page. The audit flow will then display all audit flow
  pages and their defined NetBox objects, restricted to the location for which the flow
  is running.
* **Audit Trails** document when an object has been verified to be in the specified
  location. An audit trail can either be created directly when running an audit flow, or
  imported from other systems using the API or an import form.
* **Audit Trail Sources** can be used to optionally identify the source of an audit
  trail. This option is only available when importing audit trails via the API or Import
  form.

#### Required Permissions

To run an audit flow, users need the `run` permission on the specific audit flow object.
View permissions are also required for the object from which the audit flow is initiated
(e.g. the `Site` or `Location`).

Within an audit flow, users can only see objects that they have 'view' permissions for.
Additional permissions are required to add, edit, or delete audited objects.

To mark one or more objects as seen (i.e. to create audit trails), users need the `add`
permission on the audit trail model and `view` permission on the audited objects. The
`delete` permission on audit trails allows them to undo marking an object as seen. Neither
per-row nor bulk audit actions require permissions to edit or delete the audited objects;
`view` permission on the audited objects is sufficient.

#### Creating Audit Trails

Each row of an audit flow page table begins with a button to mark an object as seen.
Clicking this button creates an audit trail for documentation. Bulk marking of multiple
objects as seen is also provided.

However, there is a way to speed up this process even more: The quick search input field
on each page automatically gets the focus. Entering values into it will trigger the
regular quick search. When the form is submitted (e.g. by hitting `[Enter]`), the value
will be processed using the object's filterset:

1. If only one result remains after filtering the current page, this object is
   automatically marked as seen.
2. If there is only one result after filtering all objects of the processed object type,
   the user will be redirected to its edit form. It is assumed that the location of the
   object is not correctly documented (e.g. the object has been moved). After submitting
   the changes, the user is returned to the audit flow page and can now mark it as seen.
3. If no matching object is found, a warning is displayed. The user must manually create
   the object.

#### Audit Reports

At this time, this plugin does not include any reporting on the current audit status of
objects, as simple-looking implementations can lead to many different ways of evaluating
and aggregating the data for different use cases. However, most, if not all,
implementations can be done with a [custom script][nbScript]:

[nbScript]: https://netboxlabs.com/docs/netbox/en/stable/customization/custom-scripts/

```Python
from django.db.models import OuterRef, Q, Subquery

from core.models import ObjectType
from dcim.models import Device, Module
from extras.scripts import Script

from netbox_inventory.models import Asset, AuditTrail


class AuditReportMissing(Script):
    description = 'Check for missing audit trails of assets'

    def test_missing_audit_assets(self) -> None:
        queryset = Asset.objects.annotate(
            last_audit_date=Subquery(
                AuditTrail.objects.filter(
                    Q(
                        object_type=ObjectType.objects.get_for_model(Asset),
                        object_id=OuterRef('pk'),
                    )
                    # Also, check for the assigned device or module of an Asset.
                    | Q(
                        object_type=ObjectType.objects.get_for_model(Device),
                        object_id=OuterRef('device__pk'),
                    )
                    | Q(
                        object_type=ObjectType.objects.get_for_model(Module),
                        object_id=OuterRef('module__pk'),
                    )
                )
                .order_by('-created')
                .values_list('created', flat=True)[:1]
            )
        )

        for asset in queryset.filter(last_audit_date__isnull=True):
            self.log_warning('No recent audit for object found.', obj=asset)
```

## Compatibility

This plugin requires netbox version 4.7 to work. Older versions of the plugin
support older netbox version as per table below:

| NetBox Version | Plugin Version |
|----------------|----------------|
|       4.5      |      2.5.x     |
|       4.6      |      2.6.x     |
|       4.7      |      2.7.x     |

See [COMPATIBILITY.md](COMPATIBILITY.md) for the minimum and maximum NetBox version of
every release.

## Installing

These steps follow the [NetBox plugin installation guide](https://netboxlabs.com/docs/netbox/plugins/installation/)
for a standard NetBox installation in `/opt/netbox`. If you use netbox-docker, see
[NetBox Docker](#netbox-docker) below.

### 1. Install the Python package

The recommended way is to add the package to NetBox's `local_requirements.txt`.
NetBox's upgrade script then installs it, and reinstalls it every time it rebuilds the
virtual environment:

```bash
$ sudo sh -c "echo 'netbox-inventory' >> /opt/netbox/local_requirements.txt"
```

> [!TIP]
> Each plugin release series supports one NetBox version (see [Compatibility](#compatibility)).
> To avoid installing a release that needs a newer NetBox, you can pin the series, e.g.
> `netbox-inventory~=2.7.0` for NetBox 4.7.

To install the development version from GitHub instead, add the archive of the `master`
branch:

```bash
$ sudo sh -c "echo 'https://github.com/ArnesSI/netbox-inventory/archive/master.tar.gz' >> /opt/netbox/local_requirements.txt"
```

### 2. Enable the plugin

Add the plugin to `PLUGINS` in `/opt/netbox/netbox/netbox/configuration.py`:

```python
PLUGINS = [
    'netbox_inventory',
]

PLUGINS_CONFIG = {
    'netbox_inventory': {},
}
```

Available configuration settings you can use in `PLUGINS_CONFIG` are described
below under [Settings](#settings).

### 3. Run the upgrade script

```bash
$ sudo /opt/netbox/upgrade.sh
```

The script installs the package, applies database migrations, collects static files
and updates the search index.

<details>
<summary>Installing without the upgrade script</summary>

Install the package with the Python interpreter from NetBox's virtual environment:

```bash
$ /opt/netbox/venv/bin/python3 -m pip install netbox-inventory
# or the development version:
$ /opt/netbox/venv/bin/python3 -m pip install https://github.com/ArnesSI/netbox-inventory/archive/master.tar.gz
```

Then enable the plugin as in step 2, apply database migrations and update the search
index:

```bash
$ source /opt/netbox/venv/bin/activate
(venv) $ cd /opt/netbox/
(venv) $ python3 netbox/manage.py migrate
(venv) $ python3 netbox/manage.py reindex --lazy
```

The plugin has no static files, so `collectstatic` is not needed.
</details>

### 4. Restart NetBox

Restart the WSGI service and the RQ workers to load the plugin:

```bash
$ sudo systemctl restart netbox netbox-rq
```

### Upgrading

Run `sudo /opt/netbox/upgrade.sh` again and restart NetBox as in step 4. The script
installs the latest release allowed by `local_requirements.txt` and applies any new
migrations. Before upgrading NetBox to a new minor version, check
[Compatibility](#compatibility) and update the version in `local_requirements.txt` if
you set one.

### NetBox Docker

Add `netbox-inventory` (or the GitHub archive URL above for the development version)
to `plugin_requirements.txt` and enable the plugin in `configuration/plugins.py` as in
step 2. See [the general instructions for using netbox-docker with plugins](https://github.com/netbox-community/netbox-docker/wiki/Using-Netbox-Plugins)
for building the image. Migrations and search index updates are applied
automatically when the containers start.

### Settings

If you want to override the defaults for the plugin, you can do so via `/opt/netbox/netbox/netbox/configuration.py`,
 or if you use netbox-docker, your `/configuration/plugins.py` file :

```python
PLUGINS = [
    'netbox_inventory'
]

PLUGINS_CONFIG = {
    "netbox_inventory": {
        # Example settings below, see "Available settings"
        # in README.md for all possible settings
        "used_status_name": "used",
        "stored_status_name": "stored",
        "sync_hardware_serial_asset_tag": True,
    },
}
```

#### Available settings

| Setting | Default value | Description |
|---------|---------------|-------------|
| `top_level_menu` | `True`| Add netbox-inventory to the top level of netbox navigation menu under Inventory heading. If set to False the plugin will add a menu item under the Plugins menu item.
| `used_status_name` | `'used'`| Status that indicates asset is in use. See "Automatic management of asset status" above for more info on this setting.
| `used_additional_status_names` | `[]` (empty list) | List of statuses that are also considered as in use.
| `stored_status_name` | `'stored'`| Status that indicates asset is in storage. See "Automatic management of asset status" above for more info on this setting.
| `stored_additional_status_names` | `['retired',]`| List of statuses that are also considered as not in use by various filters.
| `sync_hardware_serial_asset_tag` | `False` | Make the asset the source of the serial number and asset tag of the device, module, inventory item or rack it is assigned to. On assignment, and whenever the asset's serial number or asset tag changes, both are copied to the hardware, replacing its values. For inventory items, manufacturer and part ID are also set from the asset's inventory item type. When an asset is reassigned to hardware of a different device, module or rack type, the hardware's type is changed to match the asset. When an asset is unassigned, the hardware's serial number and asset tag are cleared. While an asset is assigned, its hardware's serial number and asset tag can't be edited directly. |
| `asset_unique_serial` | `False` | Require asset serial numbers to be unique across all assets, regardless of hardware kind or manufacturer. Comparison is not case sensitive. After turning this on, existing duplicates can't be edited until the duplicate is resolved. |
| `asset_unique_asset_tag` | `False` | Require asset tags to be unique across all assets, regardless of owning tenant. Comparison is not case sensitive. After turning this on, existing duplicates can't be edited until the duplicate is resolved. |
| `asset_import_create_purchase` | `False` | When importing assets, automatically create any given purchase, delivery or supplier if it doesn't exist already |
| `asset_import_create_device_type` | `False` | When importing a device type asset, automatically create manufacturer and/or device type if it doesn't exist |
| `asset_import_create_module_type` | `False` | When importing a module type asset, automatically create manufacturer and/or module type if it doesn't exist |
| `asset_import_create_inventoryitem_type` | `False` | When importing an inventory type asset, automatically create manufacturer and/or inventory item type if it doesn't exist |
| `asset_import_create_rack_type` | `False` | When importing a rack type asset, automatically create manufacturer and/or rack type if it doesn't exist |
| `asset_import_create_tenant` | `False` | When importing an asset, with owner or tenant, automatically create tenant if it doesn't exist |
| `asset_custom_fields_search_filters` | `{}` | A dictionary of custom fields and lookup types that will be added to the search filters for assets. The dictionary is in the form of `{field: [lookup_type]}`. Example: `{'asset_mac': ['icontains', 'exact']}`. |
| `asset_warranty_expire_warning_days` | `90` | Days from warranty expiration to show as warning in Warranty remaining field |
| `prefill_asset_name_create_inventoryitem` | `False` | When hardware inventory item is created from an asset, prefill the InventoryItem name to match the asset name. |
| `prefill_asset_tag_create_inventoryitem` | `False` | When hardware inventory item is created from an asset, prefill the tags to match the tags associated to the asset. |
| `audit_window` | `240` | Defines a sliding timeframe starting from the current time in minutes. If an audit trail exists for a particular object in this window, it is marked as seen when an audit trail is run to avoid repeated actions. |

You can extend or define your own status choices for Asset, via [`FIELD_CHOICES`](https://netboxlabs.com/docs/netbox/configuration/data-validation/#field_choices) setting in Netbox:

```py
FIELD_CHOICES = {
    'netbox_inventory.Asset.status+': (
        ('repair', 'In repair', 'orange'),
    ),
}
```

If you add more statuses, you should also adjust `used_additional_status_names` and `stored_additional_status_names` settings.

The possible colours can be found at [FIELD_CHOICES](https://netboxlabs.com/docs/netbox/configuration/data-validation/#field_choices).

## Common questions

### I'd like to attach documents to asset, purchase, supplier, etc

Netbox inventory supports limited file attachments for its various models. You can add images to assets, inventory item types and that is it.

If you would like to attach various other documents to purchases, deliveries, suppliers... first ask yourself if you really need those documents in netbox or could you use some other tool that is possibly in use in your organization. Netbox itself is not great at managing documents. If you decide to manage documents outside netbox, you can probably still achieve some sort of integration by using [custom links feature](https://netboxlabs.com/docs/netbox/en/stable/customization/custom-links/) to link from a netbox inventory object directly to a document in your document system.

If you really want to store document in netbox itself, then consider using [netbox_attachments plugin](https://github.com/Kani999/netbox-attachments). Here is a sample netbox configuration that will allow adding documents to suppliers, purchases and deliveries:

```python
PLUGINS = [
    'netbox_inventory',
    'netbox_attachments',
]

PLUGINS_CONFIG = {
    'netbox_attachments': {
        'applied_scope': 'model',
        'scope_filter': [
            'netbox_inventory.supplier',
            'netbox_inventory.purchase',
            'netbox_inventory.delivery',
        ],
        'display_setting': {
            "netbox_inventory.supplier": "left_page",
            "netbox_inventory.purchase": "full_width_page",
            "netbox_inventory.delivery": "right_page",
        },
    },
}
```

Look at [netbox-attachments](https://github.com/Kani999/netbox-attachments)
documentation for more configuration examples.

Here is what it looks like when viewing a purchase:

![Example using netbox_attachments plugin](docs/img/netbox_attachments_example.png)

## Models

Current plugin data model:

![Working Model](docs/img/data_model.drawio.png)

## Screenshots

Asset - List View

![Asset - List View](docs/img/asset_list.png)

Asset - Individual View

![Asset - Individual View](docs/img/asset.png)

Asset - Edit / Add View

![Asset - Edit / Add View](docs/img/asset_edit.png)

Asset - Lots of filtering options

![Asset - Filters](docs/img/asset_filters.png)

Suppliers - Individual View

![Asset - Individual View](docs/img/supplier.png)

Inventory Item Type - List View

![Asset - List View](docs/img/inventoryitem_type_list.png)

## Development

The plugin is developed against a NetBox development checkout. Set one up with NetBox's
[Getting Started](https://netboxlabs.com/docs/netbox/development/getting-started/) guide.
The [plugin development documentation](https://netboxlabs.com/docs/netbox/plugins/development/)
describes the plugin API.

### Setting up

Clone this repository next to your NetBox checkout. Install it in editable mode into
NetBox's virtual environment, so your changes are picked up without reinstalling:

```bash
git clone https://github.com/ArnesSI/netbox-inventory.git
source ~/.venv/netbox/bin/activate     # NetBox's virtual environment
pip install -e ./netbox-inventory
```

Enable the plugin in NetBox's `netbox/netbox/configuration.py`. Also set
`DEVELOPER = True`, which NetBox requires for creating migrations:

```python
DEVELOPER = True

PLUGINS = [
    'netbox_inventory',
]
```

Then apply migrations and start the development server from the `netbox/` directory of
the NetBox checkout (the one with `manage.py`):

```bash
python manage.py migrate
python manage.py runserver
```

### Database migrations

After changing models, generate a migration from the same directory:

```bash
python manage.py makemigrations netbox_inventory
```

CI runs `makemigrations --check` and fails if a migration is missing.

### Running tests

Add `netbox_inventory` to `PLUGINS` in NetBox's packaged test configuration,
`netbox/netbox/configuration_testing.py`. Then, from the `netbox/` directory of the
NetBox checkout:

```bash
export NETBOX_CONFIGURATION=netbox.configuration_testing
python manage.py test netbox_inventory.tests --parallel 4
```

* To run only some tests, give their Python path, e.g.
  `python manage.py test netbox_inventory.tests.asset.test_views`.
* `--keepdb` reuses the test database between runs. Leave it out after changing models
  or upgrading NetBox, because the kept database is then out of date.
* CI ([test.yml](.github/workflows/test.yml)) instead uses this repository's
  [testing/configuration_testing.py](testing/configuration_testing.py) as NetBox's
  configuration and runs against the NetBox versions in its matrix.

#### SQL query count baselines

List view and API tests compare the number of SQL queries with the baseline in
`netbox_inventory/tests/query_counts.json`. If you change a list queryset, table or
serializer on purpose, regenerate the baseline with a serial run (no `--parallel`) and
review the diff:

```bash
UPDATE_QUERY_COUNTS=1 python manage.py test netbox_inventory.tests
```

With an editable install, the file is written to your clone of this repository.

### Linting

CI checks the code with [Ruff](https://docs.astral.sh/ruff/), using the settings in
`pyproject.toml` and the Ruff version pinned in [lint.yml](.github/workflows/lint.yml).
Run the same check locally from the root of this repository:

```bash
ruff check netbox_inventory
```

### Translations

User-facing strings are marked for translation: `gettext_lazy()` in Python and
`{% trans %}` / `{% blocktrans %}` in templates. After adding or changing such strings,
regenerate the English source catalog and compile it. Run this from the
`netbox_inventory/` package directory with NetBox's virtual environment active (GNU
gettext must be installed):

```bash
python -m django makemessages -l en --ignore=tests --ignore=__pycache__ --no-obsolete
python -m django compilemessages -l en
```

Commit both `locale/en/LC_MESSAGES/django.po` and `django.mo`.

### Releasing

1. Set the new version in `pyproject.toml`, `netbox_inventory/version.py` and
   `netbox_inventory/tests/test_load.py`.
2. Add the release to the top of [COMPATIBILITY.md](COMPATIBILITY.md). If the supported
   NetBox version changes, also update `min_version` in `netbox_inventory/__init__.py`,
   the [Compatibility](#compatibility) table and the matrix in
   [test.yml](.github/workflows/test.yml).
3. Check the versions match, push, and wait for CI to pass:
   `python scripts/version-check.py vX.Y.Z`
4. Tag and push the tag:
   `git tag -a vX.Y.Z -m vX.Y.Z && git push origin vX.Y.Z`.
   [publish.yaml](.github/workflows/publish.yaml) checks the versions, publishes to PyPI
   and creates a draft GitHub release.
5. Edit the draft release notes (add upgrade notes, e.g. new migrations or settings)
   and publish the release.
