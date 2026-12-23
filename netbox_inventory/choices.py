from django.utils.translation import gettext_lazy as _

from utilities.choices import Choice, ChoiceSet

#
# Assets
#


class AssetStatusChoices(ChoiceSet):
    key = 'Asset.status'

    CHOICES = [
        Choice('stored', _('Stored'), color='green'),
        Choice('used', _('Used'), color='blue'),
        Choice('retired', _('Retired'), color='gray'),
    ]


class HardwareKindChoices(ChoiceSet):
    CHOICES = [
        Choice('device', _('Device')),
        Choice('module', _('Module')),
        Choice('inventoryitem', _('Inventory Item')),
        Choice('rack', _('Rack')),
    ]


#
# Deliveries
#


class PurchaseStatusChoices(ChoiceSet):
    key = 'Purchase.status'

    CHOICES = [
        Choice('open', _('Open'), color='cyan'),
        Choice('partial', _('Partial'), color='blue'),
        Choice('closed', _('Closed'), color='green'),
    ]
