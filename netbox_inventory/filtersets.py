from functools import reduce

import django_filters
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from core.models import ObjectType
from dcim.filtersets import DeviceFilterSet, InventoryItemFilterSet, ModuleFilterSet
from dcim.models import (
    Device,
    DeviceRole,
    DeviceType,
    InventoryItem,
    InventoryItemRole,
    Location,
    Manufacturer,
    Module,
    ModuleType,
    Rack,
    RackRole,
    RackType,
    Site,
)
from netbox.filtersets import NetBoxModelFilterSet, PrimaryModelFilterSet
from tenancy.filtersets import ContactModelFilterSet
from tenancy.models import Contact, ContactGroup, Tenant
from utilities import filters
from utilities.filters import ContentTypeFilter, TreeNodeMultipleChoiceFilter
from utilities.filtersets import register_filterset

from .choices import AssetStatusChoices, HardwareKindChoices, PurchaseStatusChoices
from .models import *
from .utils import get_asset_custom_fields_search_filters, query_located

__all__ = (
    'AssetFilterSet',
    'AssetRoleFilterSet',
    'AuditFlowFilterSet',
    'AuditFlowPageFilterSet',
    'AuditTrailFilterSet',
    'AuditTrailSourceFilterSet',
    'DeliveryFilterSet',
    'DeviceAssetFilterSet',
    'InventoryItemAssetFilterSet',
    'InventoryItemGroupFilterSet',
    'InventoryItemTypeFilterSet',
    'ModuleAssetFilterSet',
    'PurchaseFilterSet',
    'SupplierFilterSet',
)


#
# Assets
#


@register_filterset
class InventoryItemGroupFilterSet(PrimaryModelFilterSet):
    parent_id = django_filters.ModelMultipleChoiceFilter(
        queryset=InventoryItemGroup.objects.all(),
        label=_('Parent group (ID)'),
    )
    ancestor_id = filters.TreeNodeMultipleChoiceFilter(
        queryset=InventoryItemGroup.objects.all(),
        field_name='parent',
        lookup_expr='in',
        label=_('Inventory item group (ID)'),
    )

    class Meta:
        model = InventoryItemGroup
        fields = (
            'id',
            'name',
            'description',
        )

    def search(self, queryset, name, value):
        query = Q(Q(name__icontains=value) | Q(description__icontains=value))
        return queryset.filter(query)

@register_filterset
class AssetRoleFilterSet(PrimaryModelFilterSet):
    parent_id = django_filters.ModelMultipleChoiceFilter(
        queryset=AssetRole.objects.all(),
        label=_('Parent role (ID)'),
    )
    ancestor_id = filters.TreeNodeMultipleChoiceFilter(
        queryset=AssetRole.objects.all(),
        field_name='parent',
        lookup_expr='in',
        label=_('Asset role ancestor (ID)'),
    )

    class Meta:
        model = AssetRole
        fields = (
            'id',
            'name',
            'slug',
            'color',
            'description',
        )

    def search(self, queryset, name, value):
        query = Q(name__icontains=value) | Q(description__icontains=value)
        return queryset.filter(query)

@register_filterset
class InventoryItemTypeFilterSet(PrimaryModelFilterSet):
    manufacturer_id = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer',
        queryset=Manufacturer.objects.all(),
        label=_('Manufacturer (ID)'),
    )
    manufacturer = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer__slug',
        queryset=Manufacturer.objects.all(),
        label=_('Manufacturer (slug)'),
    )
    inventoryitem_group_id = filters.TreeNodeMultipleChoiceFilter(
        field_name='inventoryitem_group',
        queryset=InventoryItemGroup.objects.all(),
        lookup_expr='in',
        label=_('Inventory item group (ID)'),
    )

    class Meta:
        model = InventoryItemType
        fields = (
            'id',
            'manufacturer_id',
            'manufacturer',
            'model',
            'slug',
            'description',
            'part_number',
            'inventoryitem_group_id',
        )

    def search(self, queryset, name, value):
        query = Q(
            Q(model__icontains=value)
            | Q(part_number__icontains=value)
            | Q(description__icontains=value)
        )
        return queryset.filter(query)


@register_filterset
class AssetFilterSet(PrimaryModelFilterSet, ContactModelFilterSet):
    status = django_filters.MultipleChoiceFilter(
        choices=AssetStatusChoices,
    )
    role_id = filters.TreeNodeMultipleChoiceFilter(
        field_name='role',
        queryset=AssetRole.objects.all(),
        lookup_expr='in',
        label=_('Asset role (ID)'),
    )
    role = filters.TreeNodeMultipleChoiceFilter(
        field_name='role',
        queryset=AssetRole.objects.all(),
        lookup_expr='in',
        to_field_name='slug',
        label=_('Asset role (slug)'),
    )
    kind = filters.MultiValueCharFilter(
        method='filter_kind',
        label=_('Type of hardware'),
    )
    manufacturer_id = filters.MultiValueCharFilter(
        method='filter_manufacturer',
        label=_('Manufacturer (ID)'),
    )
    manufacturer_name = filters.MultiValueCharFilter(
        method='filter_manufacturer',
        label=_('Manufacturer (name)'),
    )
    device = filters.MultiValueCharFilter(
        field_name='device__name',
        lookup_expr='iexact',
        label=_('Device (name)'),
    )
    device_id = django_filters.ModelMultipleChoiceFilter(
        field_name='device',
        queryset=Device.objects.all(),
        label=_('Device (ID)'),
    )
    device_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='device_type',
        queryset=DeviceType.objects.all(),
        label=_('Device type (ID)'),
    )
    device_type = filters.MultiValueCharFilter(
        field_name='device_type__slug',
        lookup_expr='iexact',
        label=_('Device type (slug)'),
    )
    device_type_model = filters.MultiValueCharFilter(
        field_name='device_type__model',
        lookup_expr='icontains',
        label=_('Device type (model)'),
    )
    device_role_id = django_filters.ModelMultipleChoiceFilter(
        field_name='device__role',
        queryset=DeviceRole.objects.all(),
        label=_('Device role (ID)'),
    )
    device_role = filters.MultiValueCharFilter(
        field_name='device__role__slug',
        lookup_expr='iexact',
        label=_('Device role (slug)'),
    )
    module_id = django_filters.ModelMultipleChoiceFilter(
        field_name='module',
        queryset=Module.objects.all(),
        label=_('Module (ID)'),
    )
    module_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='module_type',
        queryset=ModuleType.objects.all(),
        label=_('Module type (ID)'),
    )
    module_type_model = filters.MultiValueCharFilter(
        field_name='module_type__model',
        lookup_expr='icontains',
        label=_('Module type (model)'),
    )
    inventoryitem = filters.MultiValueCharFilter(
        field_name='inventoryitem__name',
        lookup_expr='iexact',
        label=_('Inventory item (name)'),
    )
    inventoryitem_id = django_filters.ModelMultipleChoiceFilter(
        field_name='inventoryitem',
        queryset=InventoryItem.objects.all(),
        label=_('Inventory item (ID)'),
    )
    inventoryitem_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='inventoryitem_type',
        queryset=InventoryItemType.objects.all(),
        label=_('Inventory item type (ID)'),
    )
    inventoryitem_type = filters.MultiValueCharFilter(
        field_name='inventoryitem_type__slug',
        lookup_expr='iexact',
        label=_('Inventory item type (slug)'),
    )
    inventoryitem_type_model = filters.MultiValueCharFilter(
        field_name='inventoryitem_type__model',
        lookup_expr='icontains',
        label=_('Inventory item type (model)'),
    )
    inventoryitem_group_id = filters.TreeNodeMultipleChoiceFilter(
        field_name='inventoryitem_type__inventoryitem_group',
        queryset=InventoryItemGroup.objects.all(),
        lookup_expr='in',
        label=_('Inventory item group (ID)'),
    )
    inventoryitem_group_name = filters.MultiValueCharFilter(
        field_name='inventoryitem_type__inventoryitem_group__name',
        lookup_expr='icontains',
        label=_('Inventory item group (name)'),
    )
    inventoryitem_role_id = django_filters.ModelMultipleChoiceFilter(
        field_name='inventoryitem__role',
        queryset=InventoryItemRole.objects.all(),
        label=_('Inventory item role (ID)'),
    )
    inventoryitem_role = filters.MultiValueCharFilter(
        field_name='inventoryitem__role__slug',
        lookup_expr='iexact',
        label=_('Inventory item role (slug)'),
    )
    rack = filters.MultiValueCharFilter(
        field_name='rack__name',
        lookup_expr='iexact',
        label=_('Rack (name)'),
    )
    rack_id = django_filters.ModelMultipleChoiceFilter(
        field_name='rack',
        queryset=Rack.objects.all(),
        label=_('Rack (ID)'),
    )
    rack_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='rack_type',
        queryset=RackType.objects.all(),
        label=_('Rack type (ID)'),
    )
    rack_type = filters.MultiValueCharFilter(
        field_name='rack_type__slug',
        lookup_expr='iexact',
        label=_('Rack type (slug)'),
    )
    rack_type_model = filters.MultiValueCharFilter(
        field_name='rack_type__model',
        lookup_expr='icontains',
        label=_('Rack type (model)'),
    )
    rack_role_id = django_filters.ModelMultipleChoiceFilter(
        field_name='rack__role',
        queryset=RackRole.objects.all(),
        label=_('Rack role (ID)'),
    )
    rack_role = filters.MultiValueCharFilter(
        field_name='rack__role__slug',
        lookup_expr='iexact',
        label=_('Rack role (slug)'),
    )
    is_assigned = django_filters.BooleanFilter(
        method='filter_is_assigned',
        label=_('Is assigned to hardware'),
    )
    tenant_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Tenant.objects.all(),
        field_name='tenant',
        label=_('Tenant (ID)'),
    )
    tenant = django_filters.ModelMultipleChoiceFilter(
        queryset=Tenant.objects.all(),
        field_name='tenant__slug',
        to_field_name='slug',
        label=_('Tenant (slug)'),
    )
    tenant_name = filters.MultiValueCharFilter(
        field_name='tenant__name',
        lookup_expr='icontains',
        label=_('Tenant (name)'),
    )
    owning_tenant_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Tenant.objects.all(),
        field_name='owning_tenant',
        label=_('Owning tenant (ID)'),
    )
    owning_tenant = django_filters.ModelMultipleChoiceFilter(
        queryset=Tenant.objects.all(),
        field_name='owning_tenant__slug',
        to_field_name='slug',
        label=_('Owning tenant (slug)'),
    )
    owning_tenant_name = filters.MultiValueCharFilter(
        field_name='owning_tenant__name',
        lookup_expr='icontains',
        label=_('Owning tenant (name)'),
    )
    delivery_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Delivery.objects.all(),
        field_name='delivery',
        label=_('Delivery (ID)'),
    )
    delivery = django_filters.CharFilter(
        field_name='delivery__name',
        lookup_expr='iexact',
        label=_('Delivery (name)'),
    )
    purchase_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Purchase.objects.all(),
        field_name='purchase',
        label=_('Purchase (ID)'),
    )
    purchase = django_filters.CharFilter(
        field_name='purchase__name',
        lookup_expr='iexact',
        label=_('Purchase (name)'),
    )
    supplier_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Supplier.objects.all(),
        field_name='purchase__supplier',
        label=_('Supplier (ID)'),
    )
    supplier = django_filters.CharFilter(
        field_name='purchase__supplier__name',
        lookup_expr='iexact',
        label=_('Supplier (name)'),
    )
    delivery_date = filters.MultiValueDateFilter(
        field_name='delivery__date',
    )
    purchase_date = filters.MultiValueDateFilter(
        field_name='purchase__date',
    )
    storage_site_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Site.objects.all(),
        field_name='storage_location__site',
        label=_('Storage site (ID)'),
    )
    storage_location_id = TreeNodeMultipleChoiceFilter(
        queryset=Location.objects.all(),
        field_name='storage_location',
        lookup_expr='in',
        label=_('Storage location (ID)'),
    )
    installed_site_slug = filters.MultiValueCharFilter(
        method='filter_installed_site_slug',
        label=_('Installed site (slug)'),
    )
    installed_site_id = filters.MultiValueCharFilter(
        method='filter_installed',
        field_name='site',
        label=_('Installed site (ID)'),
    )
    installed_location_id = filters.MultiValueCharFilter(
        method='filter_installed',
        field_name='location',
        label=_('Installed location (ID)'),
    )
    installed_rack_id = filters.MultiValueCharFilter(
        method='filter_installed',
        field_name='rack',
        label=_('Installed rack (ID)'),
    )
    installed_device_id = filters.MultiValueCharFilter(
        method='filter_installed_device',
        field_name='id',
        label=_('Installed device (ID)'),
    )
    installed_device_name = filters.MultiValueCharFilter(
        method='filter_installed_device',
        field_name='name',
        label=_('Installed device (name)'),
    )
    located_site_id = filters.MultiValueCharFilter(
        method='filter_located',
        field_name='site',
        label=_('Located site (ID)'),
    )
    located_location_id = filters.MultiValueCharFilter(
        method='filter_located',
        field_name='location',
        label=_('Located location (ID)'),
    )
    tenant_any_id = filters.MultiValueCharFilter(
        method='filter_tenant_any',
        field_name='id',
        label=_('Any tenant (slug)'),
    )
    tenant_any = filters.MultiValueCharFilter(
        method='filter_tenant_any',
        field_name='slug',
        label=_('Any tenant (slug)'),
    )

    class Meta:
        model = Asset
        fields = (
            'id',
            'name',
            'serial',
            'asset_tag',
            'role',
            'role_id',
            'description',
            'warranty_start',
            'warranty_end',
        )

    def search(self, queryset, name, value):
        query = (
            Q(id__contains=value)
            | Q(serial__icontains=value)
            | Q(name__icontains=value)
            | Q(description__icontains=value)
            | Q(asset_tag__icontains=value)
            | Q(device_type__model__icontains=value)
            | Q(module_type__model__icontains=value)
            | Q(inventoryitem_type__model__icontains=value)
            | Q(rack_type__model__icontains=value)
            | Q(device__name__icontains=value)
            | Q(inventoryitem__name__icontains=value)
            | Q(rack__name__icontains=value)
            | Q(delivery__name__icontains=value)
            | Q(purchase__name__icontains=value)
            | Q(purchase__supplier__name__icontains=value)
            | Q(tenant__name__icontains=value)
            | Q(owning_tenant__name__icontains=value)
        )
        custom_field_filters = get_asset_custom_fields_search_filters()
        for custom_field_filter in custom_field_filters:
            query |= Q(**{custom_field_filter: value})

        return queryset.filter(query)

    def filter_kind(self, queryset, name, value):
        query = None
        for kind in HardwareKindChoices.values():
            if kind in value:
                q = Q(**{f'{kind}_type__isnull': False})
                if query:
                    query = query | q
                else:
                    query = q
        if query:
            return queryset.filter(query)
        else:
            return queryset

    def filter_manufacturer(self, queryset, name, value):
        if name == 'manufacturer_id':
            return queryset.filter(
                Q(device_type__manufacturer__in=value)
                | Q(module_type__manufacturer__in=value)
                | Q(inventoryitem_type__manufacturer__in=value)
            )
        elif name == 'manufacturer_name':
            # OR for every passed value and for all hardware types
            q = Q()
            for v in value:
                q |= Q(device_type__manufacturer__name__icontains=v)
                q |= Q(module_type__manufacturer__name__icontains=v)
                q |= Q(inventoryitem_type__manufacturer__name__icontains=v)
            return queryset.filter(q)

    def filter_is_assigned(self, queryset, name, value):
        if value:
            # is assigned to any hardware
            return queryset.filter(
                Q(device__isnull=False)
                | Q(module__isnull=False)
                | Q(inventoryitem__isnull=False)
            )
        else:
            # is not assigned to hardware kind
            return queryset.filter(
                Q(device__isnull=True)
                & Q(module__isnull=True)
                & Q(inventoryitem__isnull=True)
            )

    def filter_installed(self, queryset, name, value):
        return query_located(queryset, name, value, assets_shown='installed')

    def filter_installed_site_slug(self, queryset, name, value):
        return query_located(queryset, 'site__slug', value, assets_shown='installed')

    def filter_installed_device(self, queryset, name, value):
        return query_located(queryset, name, value, assets_shown='installed')

    def filter_located(self, queryset, name, value):
        return query_located(queryset, name, value)

    def filter_tenant_any(self, queryset, name, value):
        # filter OR for owning_tenant and tenant fields
        if name == 'slug':
            q_list = (
                Q(tenant__slug__iexact=n) | Q(owning_tenant__slug__iexact=n)
                for n in value
            )
        elif name == 'id':
            q_list = (Q(tenant__pk=n) | Q(owning_tenant__pk=n) for n in value)
        q_list = reduce(lambda a, b: a | b, q_list)
        return queryset.filter(q_list)


class HasAssetFilterMixin(NetBoxModelFilterSet):
    has_asset_assigned = django_filters.BooleanFilter(
        method='_has_asset_assigned',
        label=_('Has an asset assigned'),
    )

    def _has_asset_assigned(self, queryset, name, value):
        params = Q(assigned_asset__isnull=False)
        if value:
            return queryset.filter(params)
        return queryset.exclude(params)


class DeviceAssetFilterSet(HasAssetFilterMixin, DeviceFilterSet):
    pass


class ModuleAssetFilterSet(HasAssetFilterMixin, ModuleFilterSet):
    pass


class InventoryItemAssetFilterSet(HasAssetFilterMixin, InventoryItemFilterSet):
    pass


#
# Deliveries
#


@register_filterset
class SupplierFilterSet(PrimaryModelFilterSet, ContactModelFilterSet):
    class Meta:
        model = Supplier
        fields = (
            'id',
            'name',
            'slug',
            'description',
        )

    def search(self, queryset, name, value):
        query = Q(
            Q(name__icontains=value)
            | Q(slug__icontains=value)
            | Q(description__icontains=value)
        )
        return queryset.filter(query)


@register_filterset
class PurchaseFilterSet(PrimaryModelFilterSet):
    supplier_id = django_filters.ModelMultipleChoiceFilter(
        field_name='supplier',
        queryset=Supplier.objects.all(),
        label=_('Supplier (ID)'),
    )
    status = django_filters.MultipleChoiceFilter(
        choices=PurchaseStatusChoices,
    )

    class Meta:
        model = Purchase
        fields = ('id', 'supplier', 'name', 'date', 'description')

    def search(self, queryset, name, value):
        query = Q(
            Q(name__icontains=value)
            | Q(description__icontains=value)
            | Q(supplier__name__icontains=value)
        )
        return queryset.filter(query)


@register_filterset
class DeliveryFilterSet(PrimaryModelFilterSet):
    purchase_id = django_filters.ModelMultipleChoiceFilter(
        field_name='purchase',
        queryset=Purchase.objects.all(),
        label=_('Purchase (ID)'),
    )
    supplier_id = django_filters.ModelMultipleChoiceFilter(
        field_name='purchase__supplier',
        queryset=Supplier.objects.all(),
        label=_('Supplier (ID)'),
    )
    contact_group_id = django_filters.ModelMultipleChoiceFilter(
        queryset=ContactGroup.objects.all(),
        field_name='receiving_contact__groups',
        label=_('Contact Group (ID)'),
    )
    receiving_contact_id = django_filters.ModelMultipleChoiceFilter(
        field_name='receiving_contact',
        queryset=Contact.objects.all(),
        label=_('Contact (ID)'),
    )

    class Meta:
        model = Delivery
        fields = (
            'id',
            'name',
            'date',
            'description',
            'receiving_contact',
            'purchase',
        )

    def search(self, queryset, name, value):
        query = Q(
            Q(name__icontains=value)
            | Q(description__icontains=value)
            | Q(purchase__name__icontains=value)
            | Q(purchase__supplier__name__icontains=value)
            | Q(receiving_contact__name__icontains=value)
        )
        return queryset.filter(query)


#
# Audit
#


class BaseFlowFilterSet(PrimaryModelFilterSet):
    """
    Internal base filterset class for audit flow models.
    """

    object_type_id = django_filters.ModelMultipleChoiceFilter(
        queryset=ObjectType.objects.public(),
    )
    object_type = ContentTypeFilter()

    class Meta:
        fields = (
            'id',
            'name',
            'description',
        )

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(
            Q(name__icontains=value) | Q(description__icontains=value)
        )


@register_filterset
class AuditFlowPageFilterSet(BaseFlowFilterSet):
    assigned_flow_id = django_filters.ModelMultipleChoiceFilter(
        queryset=AuditFlow.objects.all(),
        field_name='assigned_flows',
        label=_('Assigned Audit Flow (ID)'),
    )

    class Meta(BaseFlowFilterSet.Meta):
        model = AuditFlowPage
        fields = BaseFlowFilterSet.Meta.fields + ('assigned_flow_id',)


@register_filterset
class AuditFlowFilterSet(BaseFlowFilterSet):
    page_id = django_filters.ModelMultipleChoiceFilter(
        queryset=AuditFlowPage.objects.all(),
        field_name='pages',
        label=_('Audit Flow Page (ID)'),
    )

    class Meta(BaseFlowFilterSet.Meta):
        model = AuditFlow
        fields = BaseFlowFilterSet.Meta.fields + (
            'enabled',
            'page_id',
        )


@register_filterset
class AuditTrailSourceFilterSet(PrimaryModelFilterSet):
    class Meta:
        model = AuditTrailSource
        fields = (
            'id',
            'name',
            'slug',
            'description',
        )

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(
            Q(name__icontains=value)
            | Q(slug__icontains=value)
            | Q(description__icontains=value)
        )


@register_filterset
class AuditTrailFilterSet(NetBoxModelFilterSet):
    # Disable inherited filters for nonexistent fields.
    tag = None
    tag_id = None

    object_type = ContentTypeFilter()
    source_id = django_filters.ModelMultipleChoiceFilter(
        queryset=AuditTrailSource.objects.all(),
        label=_('Source (ID)'),
    )
    source = django_filters.ModelMultipleChoiceFilter(
        field_name='source__slug',
        queryset=AuditTrailSource.objects.all(),
        to_field_name='slug',
        label=_('Source (slug)'),
    )

    class Meta:
        model = AuditTrail
        fields = (
            'id',
            'object_type_id',
            'object_id',
        )
