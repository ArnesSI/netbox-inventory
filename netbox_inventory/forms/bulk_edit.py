from django import forms
from django.utils.translation import gettext_lazy as _

from dcim.models import DeviceType, Location, Manufacturer, ModuleType, RackType
from extras.choices import *
from extras.models import *
from netbox.forms import PrimaryModelBulkEditForm
from netbox.forms.mixins import ChangelogMessageMixin
from tenancy.models import Contact, ContactGroup, Tenant
from utilities.forms import BulkEditForm, add_blank_choice
from utilities.forms.fields import ChoiceField, DynamicModelChoiceField
from utilities.forms.rendering import FieldSet
from utilities.forms.widgets import BulkEditNullBooleanSelect, DatePicker

from ..choices import AssetStatusChoices, PurchaseStatusChoices
from ..models import *

__all__ = (
    'AssetBulkEditForm',
    'AssetRoleBulkEditForm',
    'AuditFlowBulkEditForm',
    'AuditFlowPageBulkEditForm',
    'AuditFlowPageAssignmentBulkEditForm',
    'AuditTrailSourceBulkEditForm',
    'DeliveryBulkEditForm',
    'InventoryItemGroupBulkEditForm',
    'PurchaseBulkEditForm',
    'SupplierBulkEditForm',
    'InventoryItemTypeBulkEditForm',
)

#
# Assets
#


class InventoryItemGroupBulkEditForm(PrimaryModelBulkEditForm):
    parent = DynamicModelChoiceField(
        queryset=InventoryItemGroup.objects.all(),
        required=False,
    )

    model = InventoryItemGroup
    fieldsets = (
        FieldSet(
            'parent',
            'description',
        ),
    )
    nullable_fields = (
        'parent',
        'description',
    )


class InventoryItemTypeBulkEditForm(PrimaryModelBulkEditForm):
    manufacturer = DynamicModelChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        label=_('Manufacturer'),
    )
    inventoryitem_group = DynamicModelChoiceField(
        queryset=InventoryItemGroup.objects.all(),
        required=False,
        label=_('Inventory Item Group'),
    )

    model = InventoryItemType
    fieldsets = (
        FieldSet(
            'manufacturer',
            'inventoryitem_group',
            'description',
            name=_('Inventory Item Type'),
        ),
    )
    nullable_fields = (
        'inventoryitem_group',
        'description',
        'comments',
    )


class AssetBulkEditForm(PrimaryModelBulkEditForm):
    name = forms.CharField(
        required=False,
    )
    status = ChoiceField(
        choices=add_blank_choice(AssetStatusChoices),
        required=False,
        initial='',
    )
    role = DynamicModelChoiceField(
        queryset=AssetRole.objects.all(),
        required=False,
        label=_('Role'),
    )
    device_type = DynamicModelChoiceField(
        queryset=DeviceType.objects.all(),
        required=False,
        label=_('Device type'),
    )
    # FIXME figure out how to only show set null checkbox
    device = forms.CharField(
        disabled=True,
        required=False,
    )
    module_type = DynamicModelChoiceField(
        queryset=ModuleType.objects.all(),
        required=False,
        label=_('Module type'),
    )
    # FIXME figure out how to only show set null checkbox
    module = forms.CharField(
        disabled=True,
        required=False,
    )
    rack_type = DynamicModelChoiceField(
        queryset=RackType.objects.all(),
        required=False,
        label=_('Rack type'),
    )
    # FIXME figure out how to only show set null checkbox
    rack = forms.CharField(
        disabled=True,
        required=False,
    )
    owning_tenant = DynamicModelChoiceField(
        queryset=Tenant.objects.all(),
        help_text=Asset._meta.get_field('owning_tenant').help_text,
        required=not Asset._meta.get_field('owning_tenant').blank,
    )
    purchase = DynamicModelChoiceField(
        queryset=Purchase.objects.all(),
        help_text=Asset._meta.get_field('purchase').help_text,
        required=not Asset._meta.get_field('purchase').blank,
    )
    delivery = DynamicModelChoiceField(
        queryset=Delivery.objects.all(),
        help_text=Asset._meta.get_field('delivery').help_text,
        required=not Asset._meta.get_field('delivery').blank,
    )
    warranty_start = forms.DateField(
        label=_('Warranty start'),
        required=False,
        widget=DatePicker(),
    )
    warranty_end = forms.DateField(
        label=_('Warranty end'),
        required=False,
        widget=DatePicker(),
    )
    tenant = DynamicModelChoiceField(
        queryset=Tenant.objects.all(),
        help_text=Asset._meta.get_field('tenant').help_text,
        required=not Asset._meta.get_field('tenant').blank,
    )
    storage_location = DynamicModelChoiceField(
        queryset=Location.objects.all(),
        help_text=Asset._meta.get_field('storage_location').help_text,
        required=False,
    )

    model = Asset
    fieldsets = (
        FieldSet(
            'name',
            'status',
            'role',
            'description',
            name=_('General'),
        ),
        FieldSet(
            'device_type',
            'device',
            'module_type',
            'module',
            'rack_type',
            'rack',
            name=_('Hardware'),
        ),
        FieldSet(
            'owning_tenant',
            'purchase',
            'delivery',
            'warranty_start',
            'warranty_end',
            name=_('Purchase'),
        ),
        FieldSet(
            'tenant',
            name=_('Assigned to'),
        ),
        FieldSet(
            'storage_location',
            name=_('Location'),
        ),
    )
    nullable_fields = (
        'name',
        'role',
        'description',
        'device',
        'module',
        'rack',
        'owning_tenant',
        'purchase',
        'delivery',
        'tenant',
        'warranty_start',
        'warranty_end',
        'storage_location',
    )

class AssetRoleBulkEditForm(PrimaryModelBulkEditForm):
    parent = DynamicModelChoiceField(
        queryset=AssetRole.objects.all(),
        required=False,
        label=_('Parent Role'),
    )
    color = forms.CharField(
        max_length=6,
        required=False,
        label=_('Color'),
    )
    description = forms.CharField(
        max_length=200,
        required=False,
    )

    model = AssetRole
    fieldsets = (
        FieldSet(
            'parent',
            'color',
            'description',
        ),
    )
    nullable_fields = (
        'parent',
        'color',
        'description',
    )

#
# Deliveries
#


class SupplierBulkEditForm(PrimaryModelBulkEditForm):
    model = Supplier
    fieldsets = (
        FieldSet(
            'description',
            name=_('General'),
        ),
    )
    nullable_fields = ('description',)


class PurchaseBulkEditForm(PrimaryModelBulkEditForm):
    status = ChoiceField(
        choices=add_blank_choice(PurchaseStatusChoices),
        required=False,
        initial='',
    )
    date = forms.DateField(
        label=_('Date'),
        required=False,
        widget=DatePicker(),
    )
    supplier = DynamicModelChoiceField(
        queryset=Supplier.objects.all(),
        required=False,
        label=_('Supplier'),
    )

    model = Purchase
    fieldsets = (
        FieldSet(
            'date',
            'status',
            'supplier',
            'description',
            name=_('General'),
        ),
    )
    nullable_fields = (
        'date',
        'description',
    )


class DeliveryBulkEditForm(PrimaryModelBulkEditForm):
    date = forms.DateField(
        label=_('Date'),
        required=False,
        widget=DatePicker(),
    )
    purchase = DynamicModelChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        label=_('Purchase'),
    )
    contact_group = DynamicModelChoiceField(
        queryset=ContactGroup.objects.all(),
        required=False,
        null_option='None',
        label=_('Contact Group'),
        help_text=_('Filter receiving contacts by group'),
    )
    receiving_contact = DynamicModelChoiceField(
        queryset=Contact.objects.all(),
        required=False,
        label=_('Receiving Contact'),
        query_params={
            'group_id': '$contact_group',
        },
    )

    model = Delivery
    fieldsets = (
        FieldSet(
            'date',
            'purchase',
            'contact_group',
            'receiving_contact',
            'description',
            name=_('General'),
        ),
    )
    nullable_fields = (
        'date',
        'description',
        'receiving_contact',
    )


#
# Audit
#


class AuditFlowBulkEditForm(PrimaryModelBulkEditForm):
    enabled = forms.NullBooleanField(
        required=False,
        widget=BulkEditNullBooleanSelect(),
    )

    model = AuditFlow

    fieldsets = (
        FieldSet(
            'enabled',
            name=_('Attributes'),
        ),
    )


class AuditFlowPageBulkEditForm(PrimaryModelBulkEditForm):
    model = AuditFlowPage

    fieldsets = (
        FieldSet(
            'description',
            name=_('Attributes'),
        ),
    )
    nullable_fields = ('description',)


class AuditFlowPageAssignmentBulkEditForm(ChangelogMessageMixin, BulkEditForm):
    pk = forms.ModelMultipleChoiceField(
        queryset=AuditFlowPageAssignment.objects.all(),
        widget=forms.MultipleHiddenInput,
    )
    weight = forms.IntegerField(
        required=False,
    )

    fieldsets = (
        FieldSet(
            'weight',
            name=_('Attributes'),
        ),
    )


class AuditTrailSourceBulkEditForm(PrimaryModelBulkEditForm):
    model = AuditTrailSource

    fieldsets = (
        FieldSet(
            'description',
            name=_('Attributes'),
        ),
    )
    nullable_fields = ('description',)
