"""Distributed exact matcher reference job.

Usage example:
  spark-submit reconcile_exact.py --left gs://.../left --right gs://.../right --output gs://.../matches
"""
import argparse
from pyspark.sql import SparkSession, functions as F


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--left', required=True); p.add_argument('--right', required=True); p.add_argument('--output', required=True)
    args = p.parse_args()
    spark = SparkSession.builder.appName('GlobalReconExactMatch').getOrCreate()
    left = spark.read.parquet(args.left).alias('l')
    right = spark.read.parquet(args.right).alias('r')
    cond = (
        (F.col('l.tenant_id') == F.col('r.tenant_id')) &
        (F.col('l.currency') == F.col('r.currency')) &
        (F.col('l.amount') == F.col('r.amount')) &
        (F.upper(F.trim(F.col('l.reference_id'))) == F.upper(F.trim(F.col('r.reference_id'))))
    )
    matches = left.join(right, cond, 'inner').select(
        F.col('l.tenant_id'), F.col('l.id').alias('left_transaction_id'),
        F.col('r.id').alias('right_transaction_id'), F.lit('EXACT_REFERENCE_AMOUNT_CURRENCY').alias('match_type')
    )
    matches.write.mode('overwrite').parquet(args.output)
    spark.stop()

if __name__ == '__main__': main()
