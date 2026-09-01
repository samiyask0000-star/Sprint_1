from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('pantry', '0002_shoppinglistitem_consumptionlog'),
    ]

    operations = [
        migrations.AddField(
            model_name='pantryitem',
            name='price',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=10),
        ),
        migrations.RemoveField(
            model_name='pantryitem',
            name='minimum_quantity',
        ),
    ]
