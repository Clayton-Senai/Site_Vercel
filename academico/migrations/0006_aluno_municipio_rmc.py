from django.db import migrations, models


DEMO_LOCAIS = {
    "ana@example.com": (
        "CAMPINAS",
        "Rua Pastor Cícero Canuto de Lima, 71, São Bernardo, Campinas/SP",
    ),
    "bruno@example.com": (
        "AMERICANA",
        "Avenida Brasil, 85, Centro, Americana/SP",
    ),
    "carla@example.com": (
        "HORTOLANDIA",
        "Rua Professora Celina Franceschini Bueno, 100, Hortolândia/SP",
    ),
    "diego@example.com": (
        "SUMARE",
        "Rua Dom Barreto, 1303, Centro, Sumaré/SP",
    ),
    "elaine@example.com": (
        "INDAIATUBA",
        "Avenida Engenheiro Fábio Roberto Barnabé, 2800, Indaiatuba/SP",
    ),
    "felipe@example.com": (
        "VALINHOS",
        "Rua Antônio Carlos, 301, Centro, Valinhos/SP",
    ),
    "gabriela@example.com": (
        "PAULINIA",
        "Avenida Prefeito José Lozano Araújo, 1551, Paulínia/SP",
    ),
    "henrique@example.com": (
        "CAMPINAS",
        "Avenida Heitor Penteado, 1671, Parque Taquaral, Campinas/SP",
    ),
}


def atualizar_alunos_demo(apps, schema_editor):
    Aluno = apps.get_model("academico", "Aluno")
    for email, (municipio, endereco_publico) in DEMO_LOCAIS.items():
        Aluno.objects.filter(email=email).update(
            municipio=municipio,
            endereco=endereco_publico,
        )


class Migration(migrations.Migration):
    dependencies = [
        ("academico", "0005_matricula_presenca_minima_atingida"),
    ]

    operations = [
        migrations.AddField(
            model_name="aluno",
            name="municipio",
            field=models.CharField(
                choices=[
                    ("AMERICANA", "Americana"),
                    ("ARTUR_NOGUEIRA", "Artur Nogueira"),
                    ("CAMPINAS", "Campinas"),
                    ("COSMOPOLIS", "Cosmópolis"),
                    ("ENGENHEIRO_COELHO", "Engenheiro Coelho"),
                    ("HOLAMBRA", "Holambra"),
                    ("HORTOLANDIA", "Hortolândia"),
                    ("INDAIATUBA", "Indaiatuba"),
                    ("ITATIBA", "Itatiba"),
                    ("JAGUARIUNA", "Jaguariúna"),
                    ("MONTE_MOR", "Monte Mor"),
                    ("MORUNGABA", "Morungaba"),
                    ("NOVA_ODESSA", "Nova Odessa"),
                    ("PAULINIA", "Paulínia"),
                    ("PEDREIRA", "Pedreira"),
                    ("SANTA_BARBARA_DOESTE", "Santa Bárbara d'Oeste"),
                    ("SANTO_ANTONIO_DE_POSSE", "Santo Antônio de Posse"),
                    ("SUMARE", "Sumaré"),
                    ("VALINHOS", "Valinhos"),
                    ("VINHEDO", "Vinhedo"),
                ],
                db_index=True,
                default="CAMPINAS",
                max_length=24,
                verbose_name="Município (RMC)",
            ),
        ),
        migrations.RunPython(atualizar_alunos_demo, migrations.RunPython.noop),
    ]
