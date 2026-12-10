let
    Source = Csv.Document(
        File.Contents(DataFolder & "/fact_retail_sales.csv"),
        [
            Delimiter = ",",
            Encoding = 65001,
            QuoteStyle = QuoteStyle.Csv
        ]
    ),
    Headers = Table.PromoteHeaders(
        Source,
        [PromoteAllScalars = true]
    )
in
    Headers
