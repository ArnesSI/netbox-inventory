from django.utils.translation import gettext_lazy as _

from utilities.choices import ChoiceSet

#
# Assets
#


class AssetStatusChoices(ChoiceSet):
    key = 'Asset.status'

    CHOICES = [
        ('stored', _('Stored'), 'green'),
        ('used', _('Used'), 'blue'),
        ('retired', _('Retired'), 'gray'),
    ]


class HardwareKindChoices(ChoiceSet):
    CHOICES = [
        ('device', _('Device')),
        ('module', _('Module')),
        ('inventoryitem', _('Inventory Item')),
        ('rack', _('Rack')),
    ]


#
# Deliveries
#


class PurchaseStatusChoices(ChoiceSet):
    key = 'Purchase.status'

    CHOICES = [
        ('open', _('Open'), 'cyan'),
        ('partial', _('Partial'), 'blue'),
        ('closed', _('Closed'), 'green'),
    ]
