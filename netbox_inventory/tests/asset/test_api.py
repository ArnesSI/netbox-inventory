from copy import copy

from django.test import override_settings
from rest_framework import status

from core.models import ObjectType
from dcim.models import (
    Device,
    DeviceRole,
    DeviceType,
    InventoryItem,
    Manufacturer,
    ModuleType,
    RackType,
    Site,
)
from users.models import ObjectPermission
from utilities.testing import APIViewTestCases, disable_warnings

from ...models import Asset, Delivery, InventoryItemType, Purchase, Supplier
from ..custom import APITestCase
from ..settings import CONFIG_UNIQUE_ASSET_TAG_ON, CONFIG_UNIQUE_SERIAL_ON


class AssetTest(
    APITestCase,
    APIViewTestCases.GetObjectViewTestCase,
    APIViewTestCases.ListObjectsViewTestCase,
    APIViewTestCases.CreateObjectViewTestCase,
    APIViewTestCases.UpdateObjectViewTestCase,
    APIViewTestCases.DeleteObjectViewTestCase,
):
    model = Asset
    brief_fields = ['description', 'display', 'id', 'name', 'serial', 'url']

    bulk_update_data = {
        'status': 'used',
    }

    def test_assign_device_matching_device_type(self):
        """
        check assigning device to asset when asset's & device's device_type matches
        """
        # Add object-level permission
        obj_perm = ObjectPermission(name='Test permission', actions=['add', 'change'])
        obj_perm.save()
        obj_perm.users.add(self.user)
        obj_perm.object_types.add(ObjectType.objects.get_for_model(self.model))

        update_data = {'device': self.device1.pk}

        response = self.client.post(
            self._get_list_url(), self.create_data[0], format='json', **self.header
        )
        instance = self._get_queryset().get(pk=response.data['id'])
        url = self._get_detail_url(instance)
        response = self.client.patch(url, update_data, format='json', **self.header)
        self.assertHttpStatus(response, status.HTTP_200_OK)
        instance.refresh_from_db()
        self.assertInstanceEqual(
            instance, update_data, exclude=self.validation_excluded_fields, api=True
        )

    def test_assign_device_missmatch_device_type(self):
        """
        check assigning device to asset when asset's & device's device_type doesn't match
        """
        # Add object-level permission
        obj_perm = ObjectPermission(name='Test permission', actions=['add', 'change'])
        obj_perm.save()
        obj_perm.users.add(self.user)
        obj_perm.object_types.add(ObjectType.objects.get_for_model(self.model))

        update_data = {'device': self.device2.pk}

        response = self.client.post(
            self._get_list_url(), self.create_data[0], format='json', **self.header
        )
        instance = self._get_queryset().get(pk=response.data['id'])
        url = self._get_detail_url(instance)
        response = self.client.patch(url, update_data, format='json', **self.header)
        with disable_warnings('django.request'):
            self.assertHttpStatus(response, status.HTTP_400_BAD_REQUEST)

    def test_assign_inventoryitem_to_asset_device(self):
        """
        check assigning inventoryitem to asset when asset.kind is device
        """
        # Add object-level permission
        obj_perm = ObjectPermission(name='Test permission', actions=['add', 'change'])
        obj_perm.save()
        obj_perm.users.add(self.user)
        obj_perm.object_types.add(ObjectType.objects.get_for_model(self.model))

        update_data = {'inventoryitem': self.inventoryitem1.pk}

        response = self.client.post(
            self._get_list_url(), self.create_data[0], format='json', **self.header
        )
        instance = self._get_queryset().get(pk=response.data['id'])
        url = self._get_detail_url(instance)
        response = self.client.patch(url, update_data, format='json', **self.header)
        with disable_warnings('django.request'):
            self.assertHttpStatus(response, status.HTTP_400_BAD_REQUEST)

    def test_purchase_delivery_autoset(self):
        """
        check that assigning delivery without purchase auto-sets purchase
        """
        # Add object-level permission
        obj_perm = ObjectPermission(name='Test permission', actions=['add', 'change'])
        obj_perm.save()
        obj_perm.users.add(self.user)
        obj_perm.object_types.add(ObjectType.objects.get_for_model(self.model))

        create_data = self.create_data[2]
        response = self.client.post(
            self._get_list_url(), create_data, format='json', **self.header
        )
        instance = self._get_queryset().get(pk=response.data['id'])
        self.assertEqual(instance.purchase, self.purchase1)

    def test_serial_asset_tag_empty(self):
        """
        check that assigning empty string for serial or asset_tag, normalizes to None
        """
        # Add object-level permission
        obj_perm = ObjectPermission(name='Test permission', actions=['add', 'change'])
        obj_perm.save()
        obj_perm.users.add(self.user)
        obj_perm.object_types.add(ObjectType.objects.get_for_model(self.model))

        create_data = copy(self.create_data[0])
        create_data['serial'] = ''
        create_data['asset_tag'] = ''
        response = self.client.post(
            self._get_list_url(), create_data, format='json', **self.header
        )
        instance = self._get_queryset().get(pk=response.data['id'])
        self.assertEqual(instance.serial, None)
        self.assertEqual(instance.asset_tag, None)

    @override_settings(PLUGINS_CONFIG=CONFIG_UNIQUE_SERIAL_ON)
    def test_unique_serial_duplicate(self):
        """
        with asset_unique_serial enabled, serial already used by an asset of
        another hardware type is rejected
        """
        # Add object-level permission
        obj_perm = ObjectPermission(name='Test permission', actions=['add'])
        obj_perm.save()
        obj_perm.users.add(self.user)
        obj_perm.object_types.add(ObjectType.objects.get_for_model(self.model))

        create_data = copy(self.create_data[1])
        create_data['serial'] = 'ASSET1'
        response = self.client.post(
            self._get_list_url(), create_data, format='json', **self.header
        )
        with disable_warnings('django.request'):
            self.assertHttpStatus(response, status.HTTP_400_BAD_REQUEST)
        self.assertIn('serial', response.data)

    @override_settings(PLUGINS_CONFIG=CONFIG_UNIQUE_ASSET_TAG_ON)
    def test_unique_asset_tag_duplicate(self):
        """
        with asset_unique_asset_tag enabled, asset tag already used by another
        asset is rejected
        """
        # Add object-level permission
        obj_perm = ObjectPermission(name='Test permission', actions=['add'])
        obj_perm.save()
        obj_perm.users.add(self.user)
        obj_perm.object_types.add(ObjectType.objects.get_for_model(self.model))

        Asset.objects.create(
            name='Asset with tag',
            asset_tag='asset1',
            status='stored',
            device_type=self.device_type1,
        )
        create_data = copy(self.create_data[1])
        create_data['asset_tag'] = 'ASSET1'
        response = self.client.post(
            self._get_list_url(), create_data, format='json', **self.header
        )
        with disable_warnings('django.request'):
            self.assertHttpStatus(response, status.HTTP_400_BAD_REQUEST)
        self.assertIn('asset_tag', response.data)

    @classmethod
    def setUpTestData(cls):
        manufacturer = Manufacturer.objects.create(
            name='Manufacturer 1', slug='manufacturer1'
        )
        cls.device_type1 = DeviceType.objects.create(
            model='Device Type 1', slug='devicetype1', manufacturer=manufacturer
        )
        device_type2 = DeviceType.objects.create(
            model='Device Type 2', slug='devicetype2', manufacturer=manufacturer
        )
        rack_type1 = RackType.objects.create(
            model='Rack Type 1', slug='racktype1', manufacturer=manufacturer
        )
        module_type1 = ModuleType.objects.create(
            model='Module Type 1', manufacturer=manufacturer
        )
        inventoryitem_type1 = InventoryItemType.objects.create(
            model='II Type 1', manufacturer=manufacturer
        )
        site1 = Site.objects.create(name='Site 1', slug='site1')
        role1 = DeviceRole.objects.create(name='Device Role 1', slug='devicerole1')
        cls.device1 = Device.objects.create(
            name='Device 1',
            role=role1,
            device_type=cls.device_type1,
            site=site1,
            status='active',
        )
        cls.device2 = Device.objects.create(
            name='Device 2',
            role=role1,
            device_type=device_type2,
            site=site1,
            status='active',
        )
        cls.inventoryitem1 = InventoryItem.objects.create(
            device=cls.device1, name='II 1'
        )
        supplier1 = Supplier.objects.create(name='Supplier1', slug='supplier1')
        cls.purchase1 = Purchase.objects.create(
            name='Purchase1', supplier=supplier1, status='closed'
        )
        cls.delivery1 = Delivery.objects.create(
            name='Delivery1', purchase=cls.purchase1
        )

        Asset.objects.create(name='Asset 1', serial='asset1', device_type=cls.device_type1)
        Asset.objects.create(name='Asset 2', serial='asset2', device_type=cls.device_type1)
        Asset.objects.create(name='Asset 3', serial='asset3', rack_type=rack_type1)

        cls.create_data = [
            {
                'name': 'Asset 4',
                'serial': 'asset4',
                'status': 'stored',
                'device_type': cls.device_type1.pk,
                'device': None,
            },
            {
                'name': 'Asset 5',
                'serial': 'asset5',
                'status': 'stored',
                'device_type': None,
                'device': None,
                'module_type': module_type1.pk,
                'module': None,
            },
            {
                'name': 'Asset 6',
                'serial': 'asset6',
                'status': 'stored',
                'inventoryitem_type': inventoryitem_type1.pk,
                'inventoryitem': cls.inventoryitem1.pk,
                'delivery': cls.delivery1.pk,
            },
        ]
