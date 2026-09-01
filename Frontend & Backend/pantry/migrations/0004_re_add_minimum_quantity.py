from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('pantry', '0003_add_price_remove_minimum_quantity'),
    ]

    operations = [
        migrations.AddField(
            model_name='pantryitem',
            name='minimum_quantity',
            field=models.DecimalField(decimal_places=2, default=1, max_digits=10),
        ),
    ]
