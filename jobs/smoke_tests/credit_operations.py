import argparse

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def main() -> None:

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--reference-date",
        required=True
    )

    args = parser.parse_args()

    spark = (
        SparkSession.builder
        .appName("atlas-credit-operations")
        .getOrCreate()
    )

    try:

        operations = [
            (1, "Agro", 150000),
            (2, "Agro", 200000),
            (3, "Comercio", 80000),
            (4, "Comercio", 150000),
            (5, "Industria", 500000)
        ]

        df = spark.createDataFrame(
            operations,
            ["id_operacao", "segmento", "valor_credito"]
        )

        result = (
            df.groupBy("segmento")
            .agg(
                F.count("*").alias("qtd_operacoes"),
                F.sum("valor_credito").alias("valor_total")
            )
            .withColumn(
                "data_referencia",
                F.lit(args.reference_date).cast("date")
            )
        )

        result.show(truncate=False)

    finally:

        spark.stop()


if __name__ == "__main__":
    main()