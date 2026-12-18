from django.forms import ValidationError
from django.test import TestCase, override_settings

from dcim.models import Device, DeviceRole, DeviceType, Manufacturer, Site
from tenancy.models import Tenant
from utilities.exceptions import AbortRequest

from ..settings import (
    CONFIG_SYNC_OFF,
    CONFIG_SYNC_ON,
    CONFIG_UNIQUE_ASSET_TAG_ON,
    CONFIG_UNIQUE_SERIAL_ON,
)
from netbox_inventory.models import (
    Asset,
    Delivery,
    InventoryItemType,
    Purchase,
    Supplier,
)


class TestAssetModel(TestCase):
    def setUp(self):
        self.supplier1 = Supplier.objects.create(
            name='Supplier1',
            slug='supplier1',
        )
        self.purchase1 = Purchase.objects.create(
            name='Purchase1',
            supplier=self.supplier1,
            status='closed',
        )
        self.purchase2 = Purchase.objects.create(
            name='Purchase2',
            supplier=self.supplier1,
            status='closed',
        )
        self.delivery1 = Delivery.objects.create(
            name='Delivery1',
            purchase=self.purchase1,
        )
        self.site1 = Site.objects.create(
            name='site1',
            slug='site1',
            status='active',
        )
        self.manufacturer1 = Manufacturer.objects.create(
            name='manufacturer1',
            slug='manufacturer1',
        )
        self.device_type1 = DeviceType.objects.create(
            manufacturer=self.manufacturer1, model='device_type1', slug='device_type1'
        )
        self.inventoryitem_type1, _ = InventoryItemType.objects.get_or_create(
            manufacturer=self.manufacturer1,
            model='inventoryitem_type1',
            slug='inventoryitem_type1',
        )
        self.role1 = DeviceRole.objects.create(name='role1', slug='role1')
        self.asset1 = Asset.objects.create(
            asset_tag='asset1',
            serial='asset1',
            status='stored',
            device_type=self.device_type1,
        )
        self.device1 = Device.objects.create(
            site=self.site1,
            status='active',
            device_type=self.device_type1,
            role=self.role1,
            name='device1',
        )
        self.device2 = Device.objects.create(
            site=self.site1,
            status='active',
            device_type=self.device_type1,
            role=self.role1,
            name='device2',
        )

    @override_settings(PLUGINS_CONFIG=CONFIG_SYNC_ON)
    def test_update_hardware_used_on(self):
        # assign device to asset
        self.asset1.snapshot()
        self.asset1.device = self.device1
        self.asset1.full_clean()
        self.asset1.save()
        self.assertEqual(self.device1.serial, self.asset1.serial)
        self.assertEqual(self.device1.asset_tag, self.asset1.asset_tag)

        # update asset serial updates device serial
        self.asset1.snapshot()
        self.asset1.serial = 'changed'
        self.asset1.full_clean()
        self.asset1.save()
        self.assertEqual(self.device1.serial, 'changed')

        # update device serial not allowed
        self.device1.snapshot()
        self.device1.serial = 'notallowed'
        self.device1.full_clean()
        with self.assertRaises(AbortRequest):
            self.device1.save()

        # assign defferent device
        self.assertEqual(self.asset1.device, self.device1)
        self.asset1.snapshot()
        self.asset1.device = self.device2
        self.asset1.full_clean()
        self.asset1.save()
        self.device1.refresh_from_db()
        self.device2.refresh_from_db()
        self.assertEqual(self.device1.serial, '')
        self.assertEqual(self.device1.asset_tag, None)
        self.assertEqual(self.device2.serial, self.asset1.serial)
        self.assertEqual(self.device2.asset_tag, self.asset1.asset_tag)

        # unassign device from asset
        self.asset1.snapshot()
        self.asset1.device = None
        self.asset1.full_clean()
        self.asset1.save()
        self.device1.refresh_from_db()
        self.device2.refresh_from_db()
        self.assertEqual(self.device1.serial, '')
        self.assertEqual(self.device1.asset_tag, None)
        self.assertEqual(self.device2.serial, '')
        self.assertEqual(self.device2.asset_tag, None)

    @override_settings(PLUGINS_CONFIG=CONFIG_SYNC_OFF)
    def test_update_hardware_used_off(self):
        # assign device to asset
        self.asset1.snapshot()
        self.asset1.device = self.device1
        self.asset1.full_clean()
        self.asset1.save()
        self.assertEqual(self.device1.serial, '')
        self.assertEqual(self.device1.asset_tag, None)

        # update asset serial updates device serial
        self.asset1.snapshot()
        self.asset1.serial = 'changed'
        self.asset1.full_clean()
        self.asset1.save()
        self.assertEqual(self.device1.serial, '')

        # update device serial is allowed
        self.device1.snapshot()
        self.device1.serial = 'allowed'
        self.device1.full_clean()
        self.device1.save()
        self.device1.refresh_from_db()
        self.assertEqual(self.device1.serial, 'allowed')

        # assign defferent device
        self.assertEqual(self.asset1.device, self.device1)
        self.asset1.snapshot()
        self.asset1.device = self.device2
        self.asset1.full_clean()
        self.asset1.save()
        self.device1.refresh_from_db()
        self.device2.refresh_from_db()
        self.assertEqual(self.device1.serial, 'allowed')
        self.assertEqual(self.device1.asset_tag, None)
        self.assertEqual(self.device2.serial, '')
        self.assertEqual(self.device2.asset_tag, None)

        # unassign device from asset
        self.asset1.snapshot()
        self.asset1.device = None
        self.asset1.full_clean()
        self.asset1.save()
        self.device1.refresh_from_db()
        self.device2.refresh_from_db()
        self.assertEqual(self.device1.serial, 'allowed')
        self.assertEqual(self.device1.asset_tag, None)
        self.assertEqual(self.device2.serial, '')
        self.assertEqual(self.device2.asset_tag, None)

    def test_update_status(self):
        self.asset1.snapshot()
        self.asset1.device = self.device1
        self.asset1.full_clean()
        self.asset1.save()
        self.asset1.refresh_from_db()
        self.assertEqual(self.asset1.status, 'used')
        self.asset1.snapshot()
        self.asset1.device = None
        self.asset1.full_clean()
        self.asset1.save()
        self.assertEqual(self.asset1.status, 'stored')

    def test_status_device_deleted(self):
        self.asset1.snapshot()
        self.asset1.device = self.device1
        self.asset1.full_clean()
        self.asset1.save()
        self.assertEqual(self.asset1.status, 'used')
        self.device1.delete()
        self.asset1.refresh_from_db()
        self.assertEqual(self.asset1.status, 'stored')

    def test_purchase_delivery_missmatch(self):
        self.asset1.snapshot()
        self.asset1.purchase = self.purchase2
        self.asset1.delivery = self.delivery1
        with self.assertRaises(ValidationError):
            self.asset1.full_clean()

    def test_purchase_delivery_empty(self):
        self.asset1.snapshot()
        self.asset1.purchase = None
        self.asset1.delivery = self.delivery1
        with self.assertRaises(ValidationError):
            self.asset1.full_clean()

    def test_change_delivery_purchse(self):
        """
        Test that when delivery.purchase changes, asset.purchase is updated via signals
        """
        self.asset1.snapshot()
        self.asset1.purchase = self.purchase1
        self.asset1.delivery = self.delivery1
        self.asset1.full_clean()
        self.asset1.save()
        self.delivery1.purchase = self.purchase2
        self.delivery1.full_clean()
        self.delivery1.save()
        self.asset1.refresh_from_db()
        self.assertEqual(self.asset1.purchase, self.purchase2)

    @override_settings(PLUGINS_CONFIG=CONFIG_UNIQUE_SERIAL_ON)
    def test_unique_serial_on_duplicate(self):
        """
        Test that creating asset with same serial raises ValidationError
        """
        asset = Asset(
            serial='ASSET1',
            status='stored',
            inventoryitem_type=self.inventoryitem_type1,
        )
        with self.assertRaises(ValidationError) as cm:
            asset.full_clean()
        self.assertIn('serial', cm.exception.message_dict)

    @override_settings(PLUGINS_CONFIG=CONFIG_UNIQUE_SERIAL_ON)
    def test_unique_serial_on_self(self):
        """
        Test that editing an existing asset does not prevent save
        """
        self.asset1.snapshot()
        self.asset1.serial = 'ASSET1'
        self.asset1.full_clean()

    @override_settings(PLUGINS_CONFIG=CONFIG_UNIQUE_SERIAL_ON)
    def test_unique_serial_on_blank(self):
        """
        Test that assets without serial are not checked
        """
        asset = Asset(
            serial=None,
            status='stored',
            inventoryitem_type=self.inventoryitem_type1,
        )
        asset.full_clean()
        asset.save()
        asset = Asset(
            serial=None,
            status='stored',
            inventoryitem_type=self.inventoryitem_type1,
        )
        asset.full_clean()

    @override_settings(PLUGINS_CONFIG=CONFIG_UNIQUE_SERIAL_ON)
    def test_unique_serial_on_unique(self):
        """
        Test different serial is allowed
        """
        asset = Asset(
            serial='assetX',
            status='stored',
            inventoryitem_type=self.inventoryitem_type1,
        )
        asset.full_clean()
        asset.save()

    def test_unique_serial_off(self):
        """
        Test the same serial on another hardware type is allowed
        """
        asset = Asset(
            serial='asset1',
            status='stored',
            inventoryitem_type=self.inventoryitem_type1,
        )
        asset.full_clean()
        asset.save()

    @override_settings(PLUGINS_CONFIG=CONFIG_UNIQUE_ASSET_TAG_ON)
    def test_unique_asset_tag_on_duplicate(self):
        """
        Test that creating asset with same asset tag raises ValidationError
        """
        tenant1 = Tenant.objects.create(name='tenant1', slug='tenant1')
        asset = Asset(
            asset_tag='ASSET1',
            status='stored',
            inventoryitem_type=self.inventoryitem_type1,
            owning_tenant=tenant1,
        )
        with self.assertRaises(ValidationError) as cm:
            asset.full_clean()
        self.assertIn('asset_tag', cm.exception.message_dict)

    @override_settings(PLUGINS_CONFIG=CONFIG_UNIQUE_ASSET_TAG_ON)
    def test_unique_asset_tag_on_self(self):
        """
        Test that editing an existing asset does not prevent save
        """
        self.asset1.snapshot()
        self.asset1.asset_tag = 'ASSET1'
        self.asset1.full_clean()

    @override_settings(PLUGINS_CONFIG=CONFIG_UNIQUE_ASSET_TAG_ON)
    def test_unique_asset_tag_on_blank(self):
        """
        Test that assets without asset tag are not checked
        """
        asset = Asset(
            asset_tag=None,
            status='stored',
            inventoryitem_type=self.inventoryitem_type1,
        )
        asset.full_clean()
        asset.save()
        asset = Asset(
            asset_tag=None,
            status='stored',
            inventoryitem_type=self.inventoryitem_type1,
        )
        asset.full_clean()

    @override_settings(PLUGINS_CONFIG=CONFIG_UNIQUE_ASSET_TAG_ON)
    def test_unique_asset_tag_on_unique(self):
        """
        Test different asset tag is allowed
        """
        asset = Asset(
            asset_tag='assetX',
            status='stored',
            inventoryitem_type=self.inventoryitem_type1,
        )
        asset.full_clean()
        asset.save()

    def test_unique_asset_tag_off(self):
        """
        Test the same asset tag on another owning tenant is allowed
        """
        tenant1 = Tenant.objects.create(name='tenant1', slug='tenant1')
        asset = Asset(
            asset_tag='asset1',
            status='stored',
            inventoryitem_type=self.inventoryitem_type1,
            owning_tenant=tenant1,
        )
        asset.full_clean()
        asset.save()
