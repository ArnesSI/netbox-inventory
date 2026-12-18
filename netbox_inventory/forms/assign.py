from django import forms
from django.utils.translation import gettext_lazy as _

from dcim.models import Device, InventoryItem, Location, Module, Rack, Site
from netbox.forms import NetBoxModelForm
from tenancy.models import Tenant
from utilities.forms.fields import DynamicModelChoiceField
from utilities.forms.rendering import FieldSet
from utilities.forms.widgets import APISelect

from ..models import Asset

__all__ = (
    'AssetDeviceAssignForm',
    'AssetModuleAssignForm',
    'AssetInventoryItemAssignForm',
    'AssetRackAssignForm',
)


class AssetAssignMixin(forms.Form):
    name = forms.CharField(
        required=False,
        label=_('Asset name'),
        help_text=Asset._meta.get_field('name').help_text,
    )
    tenant = DynamicModelChoiceField(
        queryset=Tenant.objects.all(),
        selector=True,
        required=False,
        help_text=Asset._meta.get_field('tenant').help_text,
    )

    def _clean_hardware_type(self, kind):
        hardware_type = self.cleaned_data[f'{kind}_type']
        if getattr(self.instance, f'{kind}_type') != hardware_type:
            raise forms.ValidationError(
                _('You are not allowed to change {kind}_type').format(kind=kind)
            )
        return hardware_type

    def _clean_hardware(self, kind):
        """
        Args:
            kind (str): one of device, module, inventoryitem, rack
        """
        hardware = self.cleaned_data[kind]
        if hardware:
            instance_hardware = getattr(self.instance, kind)
            if instance_hardware == hardware:
                # field was not changed
                return hardware

            if getattr(hardware, f'{kind}_type') != getattr(
                self.instance, f'{kind}_type'
            ):
                raise forms.ValidationError(
                    _(
                        "{kind} type of selected {kind} does not match asset's {kind} type"
                    ).format(kind=kind)
                )

            if Asset.objects.filter(**{kind: hardware}).exists():
                raise forms.ValidationError(
                    _('{kind} {hardware} already has asset assigned').format(
                        kind=kind, hardware=hardware
                    )
                )

        setattr(self.instance, kind, hardware)
        return hardware

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # remove tags field from form
        self.fields.pop('tags')

        # Remove Custom Fields from form
        for cf_name in self.custom_fields.keys():
            self.fields.pop(cf_name, None)
        self.custom_fields = {}
        self.custom_fields_groups = {}


class AssetDeviceAssignForm(AssetAssignMixin, NetBoxModelForm):
    site = DynamicModelChoiceField(
        queryset=Site.objects.all(),
        required=False,
        initial_params={'devices': '$device'},
    )
    device = DynamicModelChoiceField(
        queryset=Device.objects.all(),
        query_params={'device_type_id': '$device_type', 'site_id': '$site'},
        label=_('Device'),
        required=False,
        help_text=_('Set to empty to unassign asset from device'),
        widget=APISelect(
            api_url='/api/plugins/inventory/dcim/devices/',
            attrs={
                'data-static-params': '[{"queryParam":"has_asset_assigned","queryValue":"false"}]',
            },
        ),
    )

    fieldsets = (
        FieldSet('name', name=_('Asset')),
        FieldSet('site', 'device', name=_('Device')),
        FieldSet('tenant', name=_('Assigned to')),
    )

    class Meta:
        model = Asset
        fields = ('device_type', 'name', 'site', 'device', 'tenant')
        widgets = {'device_type': forms.HiddenInput()}

    def clean_device_type(self):
        return self._clean_hardware_type('device')

    def clean_device(self):
        return self._clean_hardware('device')


class AssetModuleAssignForm(AssetAssignMixin, NetBoxModelForm):
    site = DynamicModelChoiceField(
        queryset=Site.objects.all(),
        required=False,
        initial_params={'devices__modules': '$module'},
    )
    on_device = DynamicModelChoiceField(
        queryset=Device.objects.all(),
        query_params={'site_id': '$site'},
        selector=True,
        required=False,
        initial_params={'modules': '$module'},
    )
    module = DynamicModelChoiceField(
        queryset=Module.objects.all(),
        query_params={'module_type_id': '$module_type', 'device_id': '$on_device'},
        label=_('Module'),
        required=False,
        help_text=_('Set to empty to unassign asset from module'),
        widget=APISelect(
            api_url='/api/plugins/inventory/dcim/modules/',
            attrs={
                'data-static-params': '[{"queryParam":"has_asset_assigned","queryValue":"false"}]',
            },
        ),
    )

    fieldsets = (
        FieldSet('name', name=_('Asset')),
        FieldSet('site', 'on_device', 'module', name=_('Module')),
        FieldSet('tenant', name=_('Tenancy')),
    )

    class Meta:
        model = Asset
        fields = (
            'module_type',
            'name',
            'site',
            'on_device',
            'module',
            'tenant',
        )
        widgets = {'module_type': forms.HiddenInput()}

    def clean_module_type(self):
        return self._clean_hardware_type('module')

    def clean_module(self):
        return self._clean_hardware('module')


class AssetInventoryItemAssignForm(AssetAssignMixin, NetBoxModelForm):
    site = DynamicModelChoiceField(
        queryset=Site.objects.all(),
        required=False,
        initial_params={'devices__inventoryitems': '$inventoryitem'},
    )
    on_device = DynamicModelChoiceField(
        queryset=Device.objects.all(),
        query_params={'site_id': '$site'},
        selector=True,
        required=False,
        initial_params={'inventoryitems': '$inventoryitem'},
    )
    inventoryitem = DynamicModelChoiceField(
        queryset=InventoryItem.objects.all(),
        # we can't filter on inventoryitem_type because inventoryitem doesn't
        # have relation to inventoryitem_type
        query_params={'device_id': '$on_device'},
        label=_('Inventory item'),
        required=False,
        help_text=_('Set to empty to unassign asset from inventory item'),
        widget=APISelect(
            api_url='/api/plugins/inventory/dcim/inventory-items/',
            attrs={
                'data-static-params': '[{"queryParam":"has_asset_assigned","queryValue":"false"}]',
            },
        ),
    )

    fieldsets = (
        FieldSet('name', name=_('Asset')),
        FieldSet('site', 'on_device', 'inventoryitem', name=_('Inventory Item')),
        FieldSet('tenant', name=_('Tenancy')),
    )

    class Meta:
        model = Asset
        fields = (
            'inventoryitem_type',
            'name',
            'on_device',
            'inventoryitem',
            'tenant',
        )
        widgets = {'inventoryitem_type': forms.HiddenInput()}

    def clean_inventoryitem_type(self):
        return self._clean_hardware_type('inventoryitem')

    def clean_inventoryitem(self):
        inventoryitem = self.cleaned_data['inventoryitem']
        if inventoryitem:
            if self.instance.inventoryitem == inventoryitem:
                # field was not changed
                return inventoryitem

            if Asset.objects.filter(inventoryitem=inventoryitem).exists():
                raise forms.ValidationError(
                    _('Inventory item {item} already has asset assigned').format(
                        item=inventoryitem
                    )
                )

        self.instance.inventoryitem = inventoryitem
        return inventoryitem


class AssetRackAssignForm(AssetAssignMixin, NetBoxModelForm):
    site = DynamicModelChoiceField(
        queryset=Site.objects.all(),
        required=False,
        initial_params={'racks': '$rack'},
    )
    location = DynamicModelChoiceField(
        queryset=Location.objects.all(),
        required=False,
        query_params={'site_id': '$site'},
        initial_params={'racks': '$rack'},
    )
    rack = DynamicModelChoiceField(
        queryset=Rack.objects.all(),
        query_params={
            'rack_type_id': '$rack_type',
            'site_id': '$site',
            'location_id': '$location',
        },
        label=_('Rack'),
        required=False,
        help_text=_('Set to empty to unassign asset from rack'),
    )

    fieldsets = (
        FieldSet('name', name=_('Asset')),
        FieldSet('site', 'location', 'rack', name=_('Rack')),
        FieldSet('tenant', name=_('Tenancy')),
    )

    class Meta:
        model = Asset
        fields = ('rack_type', 'name', 'site', 'location', 'rack', 'tenant')
        widgets = {'rack_type': forms.HiddenInput()}

    def clean_rack_type(self):
        return self._clean_hardware_type('rack')

    def clean_rack(self):
        return self._clean_hardware('rack')
