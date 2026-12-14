"""Helpers shared by the import / rebuild commands."""
import time

from tqdm import tqdm

from matching.engine import get_engine
from matching.models import to_bytes


def embed_in_batches(objs, text_attr, batch_size, desc, save_batch):
    """Embed objs[i].<text_attr> in batches with a progress bar; call save_batch(list_of_objs) after each batch.

    Texts must already be cleaned. Embedding batch by batch gives the same vectors as one big call
    (every text is embedded independently) but shows progress and saves as it goes.
    """
    engine = get_engine()
    t0 = time.time()
    with tqdm(total=len(objs), desc=desc, unit="text") as bar:
        for start in range(0, len(objs), batch_size):
            batch = objs[start:start + batch_size]
            E = engine.embed([getattr(o, text_attr) for o in batch])
            for o, v in zip(batch, E):
                o.embedding = to_bytes(v)
                o.embedding_model = engine.model_id
            save_batch(batch)
            bar.update(len(batch))
    return engine, time.time() - t0
