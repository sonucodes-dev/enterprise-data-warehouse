from itertools import islice


def create_batches(records, batch_size=5000):
    if batch_size <= 0:
        raise ValueError("Batch size must be positive.")

    iterator = iter(records)

    while True:
        batch = list(islice(iterator, batch_size))

        if not batch:
            break

        yield batch
