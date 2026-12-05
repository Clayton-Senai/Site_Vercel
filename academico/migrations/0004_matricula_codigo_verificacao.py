import uuid

from django.db import migrations, models


def preencher_codigos(apps, schema_editor):
    Matricula = apps.get_model("academico", "Matricula")
    banco = schema_editor.connection.alias
    for matricula in Matricula.objects.using(banco).filter(codigo_verificacao__isnull=True).only("pk").iterator():
        Matricula.objects.using(banco).filter(pk=matricula.pk).update(codigo_verificacao=uuid.uuid4())


class Migration(migrations.Migration):
    dependencies = [("academico", "0003_curso_conteudo_programatico_matricula_data_conclusao")]

    operations = [
        migrations.AddField(
            model_name="matricula",
            name="codigo_verificacao",
            field=models.UUIDField(editable=False, null=True, verbose_name="Código de verificação"),
        ),
        migrations.RunPython(preencher_codigos, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="matricula",
            name="codigo_verificacao",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, verbose_name="Código de verificação"),
        ),
    ]
