from django import forms
from django.utils.translation import gettext_lazy as _

from core.models import ObjectType
from dcim.models import (
    Device,
    DeviceRole,
    DeviceType,
    InventoryItemRole,
    Location,
    Manufacturer,
    ModuleType,
    Rack,
    RackRole,
    RackType,
    Site,
)
from netbox.forms import NetBoxModelFilterSetForm, PrimaryModelFilterSetForm
from tenancy.forms import ContactModelFilterForm
from tenancy.models import Contact, ContactGroup, Tenant
from utilities.forms import BOOLEAN_WITH_BLANK_CHOICES
from utilities.forms.fields import (
    ContentTypeChoiceField,
    DynamicModelMultipleChoiceField,
    MultipleChoiceField,
    TagFilterField,
)
from utilities.forms.rendering import FieldSet
from utilities.forms.widgets import DatePicker, DateTimePicker

from ..choices import AssetStatusChoices, HardwareKindChoices, PurchaseStatusChoices
from ..models import *

__all__ = (
    'AssetFilterForm',
    'AssetRoleFilterForm',
    'AuditFlowFilterForm',
    'AuditFlowPageFilterForm',
    'AuditTrailFilterForm',
    'AuditTrailSourceFilterForm',
    'DeliveryFilterForm',
    'InventoryItemGroupFilterForm',
    'InventoryItemTypeFilterForm',
    'SupplierFilterForm',
    'PurchaseFilterForm',
)


#
# Assets
#


class InventoryItemGroupFilterForm(PrimaryModelFilterSetForm):
    model = InventoryItemGroup
    fieldsets = (
        FieldSet(
            'q',
            'filter_id',
            'tag',
            'owner_id',
        ),
        FieldSet(
            'parent_id',
            'name',
            'description',
            name=_('Attributes'),
        ),
    )
    parent_id = DynamicModelMultipleChoiceField(
        queryset=InventoryItemGroup.objects.all(),
        required=False,
        null_option='None',
        label=_('Parent group'),
    )
    name = forms.CharField(
        required=False,
        label=_('Name'),
    )
    description = forms.CharField(
        required=False,
        label=_('Description'),
    )
    tag = TagFilterField(model)

class AssetRoleFilterForm(PrimaryModelFilterSetForm):
    model = AssetRole
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet(
            'parent_id',
            'name',
            'color',
            'description',
            name=_('Attributes'),
        ),
    )
    parent_id = DynamicModelMultipleChoiceField(
        queryset=AssetRole.objects.all(),
        required=False,
        null_option='None',
        label=_('Parent role'),
    )
    name = forms.CharField(
        required=False,
        label=_('Name'),
    )
    color = forms.CharField(
        required=False,
        label=_('Color'),
    )
    description = forms.CharField(
        required=False,
        label=_('Description'),
    )
    tag = TagFilterField(model)

class InventoryItemTypeFilterForm(PrimaryModelFilterSetForm):
    model = InventoryItemType
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet(
            'slug',
            'description',
            'manufacturer_id',
            'inventoryitem_group_id',
            name=_('Attributes'),
        ),
    )
    slug = forms.CharField(
        required=False,
        label=_('Slug'),
    )
    description = forms.CharField(
        required=False,
        label=_('Description'),
    )
    manufacturer_id = DynamicModelMultipleChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        label=_('Manufacturer'),
    )
    inventoryitem_group_id = DynamicModelMultipleChoiceField(
        queryset=InventoryItemGroup.objects.all(),
        required=False,
        null_option='None',
        label=_('Inventory Item Group'),
    )
    tag = TagFilterField(model)


class AssetFilterForm(ContactModelFilterForm, PrimaryModelFilterSetForm):
    model = Asset
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet(
            'status',
            'name',
            'role_id',
            'description',
            'asset_tag',
            name=_('Attributes'),
        ),
        FieldSet(
            'serial',
            'kind',
            'manufacturer_id',
            'device_type_id',
            'device_role_id',
            'module_type_id',
            'inventoryitem_type_id',
            'inventoryitem_group_id',
            'inventoryitem_role_id',
            'rack_type_id',
            'rack_role_id',
            'is_assigned',
            name=_('Hardware'),
        ),
        FieldSet('tenant_id', name=_('Usage')),
        FieldSet('contact_group', 'contact_role', 'contact', name=_('Contacts')),
        FieldSet(
            'owning_tenant_id',
            'delivery_id',
            'purchase_id',
            'supplier_id',
            'delivery_date',
            'purchase_date',
            'warranty_start',
            'warranty_end',
            name=_('Purchase'),
        ),
        FieldSet(
            'storage_site_id',
            'storage_location_id',
            'installed_site_id',
            'installed_location_id',
            'installed_rack_id',
            'installed_device_id',
            'located_site_id',
            'located_location_id',
            name=_('Location'),
        ),
    )

    status = MultipleChoiceField(
        choices=AssetStatusChoices,
        required=False,
    )
    name = forms.CharField(
        required=False,
        label=_('Name'),
    )
    description = forms.CharField(
        required=False,
        label=_('Description'),
    )
    asset_tag = forms.CharField(
        required=False,
        label=_('Asset tag'),
    )
    serial = forms.CharField(
        required=False,
        label=_('Serial number'),
    )
    role_id = DynamicModelMultipleChoiceField(
        queryset=AssetRole.objects.all(),
        required=False,
        null_option='None',
        label=_('Asset role'),
    )
    kind = MultipleChoiceField(
        choices=HardwareKindChoices,
        required=False,
        help_text=_('Type of hardware'),
    )
    manufacturer_id = DynamicModelMultipleChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        label=_('Manufacturer'),
    )
    device_type_id = DynamicModelMultipleChoiceField(
        queryset=DeviceType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer_id',
        },
        label=_('Device type'),
    )
    device_role_id = DynamicModelMultipleChoiceField(
        queryset=DeviceRole.objects.all(),
        required=False,
        label=_('Device role'),
    )
    module_type_id = DynamicModelMultipleChoiceField(
        queryset=ModuleType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer',
        },
        label=_('Module type'),
    )
    inventoryitem_type_id = DynamicModelMultipleChoiceField(
        queryset=InventoryItemType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer',
        },
        label=_('Inventory item type'),
    )
    inventoryitem_group_id = DynamicModelMultipleChoiceField(
        queryset=InventoryItemGroup.objects.all(),
        required=False,
        label=_('Inventory item group'),
    )
    inventoryitem_role_id = DynamicModelMultipleChoiceField(
        queryset=InventoryItemRole.objects.all(),
        required=False,
        label=_('Inventory item role'),
    )
    rack_type_id = DynamicModelMultipleChoiceField(
        queryset=RackType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer_id',
        },
        label=_('Rack type'),
    )
    rack_role_id = DynamicModelMultipleChoiceField(
        queryset=RackRole.objects.all(),
        required=False,
        label=_('Rack role'),
    )
    is_assigned = forms.NullBooleanField(
        required=False,
        label=_('Is assigned to hardware'),
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    tenant_id = DynamicModelMultipleChoiceField(
        queryset=Tenant.objects.all(),
        required=False,
        null_option='None',
        label=_('Tenant'),
    )
    owning_tenant_id = DynamicModelMultipleChoiceField(
        queryset=Tenant.objects.all(),
        required=False,
        null_option='None',
        label=_('Owning tenant'),
    )
    delivery_id = DynamicModelMultipleChoiceField(
        queryset=Delivery.objects.all(),
        required=False,
        null_option='None',
        label=_('Delivery'),
    )
    purchase_id = DynamicModelMultipleChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        null_option='None',
        label=_('Purchase'),
    )
    supplier_id = DynamicModelMultipleChoiceField(
        queryset=Supplier.objects.all(),
        required=False,
        null_option='None',
        label=_('Supplier'),
    )
    delivery_date = forms.DateField(
        required=False,
        label=_('Delivery date'),
        widget=DatePicker,
    )
    purchase_date = forms.DateField(
        required=False,
        label=_('Purchase date'),
        widget=DatePicker,
    )
    warranty_start = forms.DateField(
        required=False,
        label=_('Warranty start'),
        widget=DatePicker,
    )
    warranty_end = forms.DateField(
        required=False,
        label=_('Warranty end'),
        widget=DatePicker,
    )
    storage_site_id = DynamicModelMultipleChoiceField(
        queryset=Site.objects.all(),
        required=False,
        label=_('Storage site'),
        help_text=_('When not in use asset is stored here'),
    )
    storage_location_id = DynamicModelMultipleChoiceField(
        queryset=Location.objects.all(),
        required=False,
        null_option='None',
        query_params={
            'site_id': '$storage_site_id',
        },
        label=_('Storage location'),
        help_text=_('When not in use asset is stored here'),
    )
    installed_site_id = DynamicModelMultipleChoiceField(
        queryset=Site.objects.all(),
        required=False,
        label=_('Installed at site'),
        help_text=_('Currently installed here'),
    )
    installed_location_id = DynamicModelMultipleChoiceField(
        queryset=Location.objects.all(),
        required=False,
        query_params={
            'site_id': '$installed_site_id',
        },
        label=_('Installed at location'),
        help_text=_('Currently installed here'),
    )
    installed_rack_id = DynamicModelMultipleChoiceField(
        queryset=Rack.objects.all(),
        required=False,
        query_params={
            'site_id': '$installed_site_id',
            'location_id': '$installed_location_id',
        },
        label=_('Installed in rack'),
        help_text=_('Currently installed here'),
    )
    installed_device_id = DynamicModelMultipleChoiceField(
        queryset=Device.objects.all(),
        required=False,
        query_params={
            'site_id': '$installed_site_id',
            'location_id': '$installed_location_id',
            'rack_id': '$installed_rack_id',
        },
        label=_('Installed in device'),
    )
    located_site_id = DynamicModelMultipleChoiceField(
        queryset=Site.objects.all(),
        required=False,
        label=_('Located at site'),
        help_text=_('Currently installed or stored here'),
    )
    located_location_id = DynamicModelMultipleChoiceField(
        queryset=Location.objects.all(),
        required=False,
        query_params={
            'site_id': '$located_site_id',
        },
        label=_('Located at location'),
        help_text=_('Currently installed or stored here'),
    )
    tag = TagFilterField(model)


#
# Deliveries
#


class SupplierFilterForm(ContactModelFilterForm, PrimaryModelFilterSetForm):
    model = Supplier
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet('name', 'slug', 'description', name=_('Attributes')),
        FieldSet('contact_group', 'contact_role', 'contact', name=_('Contacts')),
    )

    name = forms.CharField(
        required=False,
        label=_('Name'),
    )
    slug = forms.CharField(
        required=False,
        label=_('Slug'),
    )
    description = forms.CharField(
        required=False,
        label=_('Description'),
    )
    contact_group = DynamicModelMultipleChoiceField(
        queryset=ContactGroup.objects.all(),
        required=False,
        null_option='None',
        label=_('Contact Group'),
    )
    contact = DynamicModelMultipleChoiceField(
        queryset=Contact.objects.all(),
        required=False,
        null_option='None',
        query_params={
            'group_id': '$contact_group',
        },
        label=_('Contact'),
    )

    tag = TagFilterField(model)


class PurchaseFilterForm(PrimaryModelFilterSetForm):
    model = Purchase
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet(
            'name', 'description', 'supplier_id', 'status', 'date', name=_('Attributes')
        ),
    )

    name = forms.CharField(
        required=False,
        label=_('Name'),
    )
    description = forms.CharField(
        required=False,
        label=_('Description'),
    )
    supplier_id = DynamicModelMultipleChoiceField(
        queryset=Supplier.objects.all(),
        required=False,
        label=_('Supplier'),
    )
    status = MultipleChoiceField(
        choices=PurchaseStatusChoices,
        required=False,
    )
    date = forms.DateField(label=_('Purchase date'), required=False, widget=DatePicker)
    tag = TagFilterField(model)


class DeliveryFilterForm(PrimaryModelFilterSetForm):
    model = Delivery
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet(
            'name',
            'description',
            'supplier_id',
            'purchase_id',
            'contact_group_id',
            'receiving_contact_id',
            'date',
            name=_('Attributes'),
        ),
    )

    name = forms.CharField(
        required=False,
        label=_('Name'),
    )
    description = forms.CharField(
        required=False,
        label=_('Description'),
    )
    supplier_id = DynamicModelMultipleChoiceField(
        queryset=Supplier.objects.all(),
        required=False,
        label=_('Supplier'),
    )
    purchase_id = DynamicModelMultipleChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        query_params={
            'supplier_id': '$supplier_id',
        },
        label=_('Purchase'),
    )
    contact_group_id = DynamicModelMultipleChoiceField(
        queryset=ContactGroup.objects.all(),
        required=False,
        null_option='None',
        label=_('Contact Group'),
    )
    receiving_contact_id = DynamicModelMultipleChoiceField(
        queryset=Contact.objects.all(),
        required=False,
        query_params={
            'group_id': '$contact_group_id',
        },
        null_option='None',
        label=_('Receiving contact'),
    )
    date = forms.DateField(label=_('Delivery date'), required=False, widget=DatePicker)
    tag = TagFilterField(model)


#
# Audit
#


class BaseFlowFilterForm(PrimaryModelFilterSetForm):
    """
    Internal base filter form class for audit flow models.
    """

    name = forms.CharField(
        required=False,
        label=_('Name'),
    )
    description = forms.CharField(
        required=False,
        label=_('Description'),
    )
    object_type_id = ContentTypeChoiceField(
        queryset=ObjectType.objects.public(),
        required=False,
        label=_('Object type'),
    )


class AuditFlowPageFilterForm(BaseFlowFilterForm):
    model = AuditFlowPage

    assigned_flow_id = DynamicModelMultipleChoiceField(
        queryset=AuditFlow.objects.all(),
        required=False,
        null_option='None',
        label=_('Audit flow'),
    )

    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet('name', 'description', name=_('Attributes')),
        FieldSet(
            'object_type_id',
            'assigned_flow_id',
            name=_('Assignment'),
        ),
    )


class AuditFlowFilterForm(BaseFlowFilterForm):
    model = AuditFlow

    enabled = forms.NullBooleanField(
        required=False,
        label=_('Enabled'),
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )

    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet('name', 'description', 'enabled', name=_('Attributes')),
        FieldSet(
            'object_type_id',
            name=_('Assignment'),
        ),
    )


class AuditTrailSourceFilterForm(PrimaryModelFilterSetForm):
    model = AuditTrailSource

    name = forms.CharField(
        required=False,
        label=_('Name'),
    )
    slug = forms.CharField(
        required=False,
        label=_('Slug'),
    )
    description = forms.CharField(
        required=False,
        label=_('Description'),
    )
    tag = TagFilterField(model)

    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet('name', 'slug', 'description', name=_('Attributes')),
    )


class AuditTrailFilterForm(NetBoxModelFilterSetForm):
    model = AuditTrail

    object_type_id = ContentTypeChoiceField(
        queryset=ObjectType.objects.public(),
        required=False,
        label=_('Object type'),
    )
    source_id = DynamicModelMultipleChoiceField(
        queryset=AuditTrailSource.objects.all(),
        required=False,
        null_option='None',
        label=_('Source'),
    )
    created__gte = forms.DateTimeField(
        required=False,
        label=_('After'),
        widget=DateTimePicker(),
    )
    created__lt = forms.DateTimeField(
        required=False,
        label=_('Before'),
        widget=DateTimePicker(),
    )

    fieldsets = (
        FieldSet('q', 'filter_id'),
        FieldSet(
            'created__gte',
            'created__lt',
            name=_('Time'),
        ),
        FieldSet(
            'object_type_id',
            'source_id',
            name=_('Assignment'),
        ),
    )
