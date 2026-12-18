from django.test import override_settings
from django.urls import reverse

from core.models import ObjectType
from dcim.models import Device, DeviceRole, DeviceType, Manufacturer, Site
from users.models import ObjectPermission
from utilities.testing import TestCase

from ..settings import CONFIG_SYNC_OFF
from netbox_inventory.models import Asset


@override_settings(PLUGINS_CONFIG=CONFIG_SYNC_OFF)
class AssetInfoExtensionTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        manufacturer = Manufacturer.objects.create(
            name='manufacturer1', slug='manufacturer1'
        )
        device_type = DeviceType.objects.create(
            model='device_type1',
            slug='device_type1',
            manufacturer=manufacturer,
            u_height=1,
        )
        role = DeviceRole.objects.create(name='role1', slug='role1')
        site = Site.objects.create(name='site1', slug='site1')
        cls.device = Device.objects.create(
            name='device1',
            device_type=device_type,
            role=role,
            site=site,
        )
        cls.asset = Asset.objects.create(
            status='used',
            name='secret-asset-name',
            serial='secret-asset-serial',
            asset_tag='secret-asset-tag',
            device_type=device_type,
            device=cls.device,
        )
        cls.other_asset = Asset.objects.create(
            status='stored',
            serial='other-asset-serial',
            device_type=device_type,
        )

    def _grant_device_view(self):
        obj_perm = ObjectPermission(name='view device', actions=['view'])
        obj_perm.save()
        obj_perm.users.add(self.user)
        obj_perm.object_types.add(ObjectType.objects.get_for_model(Device))

    def test_asset_info_hidden_without_asset_view_permission(self):
        self._grant_device_view()

        response = self.client.get(self.device.get_absolute_url())
        self.assertHttpStatus(response, 200)
        content = response.content.decode()
        self.assertNotIn(self.asset.serial, content)
        self.assertNotIn(self.asset.asset_tag, content)
        self.assertNotIn(self.asset.name, content)
        self.assertNotIn(
            reverse('plugins:netbox_inventory:asset', args=[self.asset.pk]),
            content,
        )

    def test_asset_info_hidden_for_asset_outside_permission_constraints(self):
        self._grant_device_view()
        obj_perm = ObjectPermission(
            name='view other asset',
            actions=['view'],
            constraints={'pk': self.other_asset.pk},
        )
        obj_perm.save()
        obj_perm.users.add(self.user)
        obj_perm.object_types.add(ObjectType.objects.get_for_model(Asset))

        response = self.client.get(self.device.get_absolute_url())
        self.assertHttpStatus(response, 200)
        content = response.content.decode()
        self.assertNotIn(self.asset.serial, content)
        self.assertNotIn(self.asset.name, content)
        self.assertNotIn(
            reverse('plugins:netbox_inventory:asset', args=[self.asset.pk]),
            content,
        )

    def test_asset_info_shown_with_asset_view_permission(self):
        self._grant_device_view()
        self.add_permissions('netbox_inventory.view_asset')

        response = self.client.get(self.device.get_absolute_url())
        self.assertHttpStatus(response, 200)
        self.assertContains(response, self.asset.serial)
        self.assertContains(response, self.asset.name)
        self.assertContains(
            response,
            reverse('plugins:netbox_inventory:asset', args=[self.asset.pk]),
        )
