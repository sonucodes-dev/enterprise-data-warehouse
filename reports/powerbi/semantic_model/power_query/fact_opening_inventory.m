let
    Source = Csv.Document(
        File.Contents(DataFolder & "/fact_opening_inventory.csv"),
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
