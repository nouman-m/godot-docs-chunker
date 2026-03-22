import click
from .pipeline import Pipeline
from .storage.chromadb_store import ChromaDBStore


@click.group()
def cli():
    """Godot Documentation Chunker - RAG Pipeline"""
    pass


@cli.command()
@click.option('--classes-only', is_flag=True, help='Process class docs only')
@click.option('--prose-only', is_flag=True, help='Process prose docs only')
@click.option('--config', default=None, help='Path to config.yaml')
def run(classes_only, prose_only, config):
    """Run the chunking pipeline."""
    pipeline = Pipeline(config)
    pipeline.run(classes_only=classes_only, prose_only=prose_only)


@cli.command()
@click.argument('query')
@click.option('-n', '--n-results', default=5, help='Number of results')
@click.option('--collection', default='class_docs', help='Collection to search')
@click.option('--config', default=None, help='Path to config.yaml')
def search(query, n_results, collection, config):
    """Search the indexed documentation."""
    pipeline = Pipeline(config)
    pipeline._init_embeddings()

    store = pipeline._get_store(collection)
    query_embedding = pipeline.embeddings.embed_query(query)
    results = store.query(query_embedding, n_results=n_results)

    for i, r in enumerate(results):
        click.echo(f"\n{'='*60}")
        click.echo(f"Result {i+1} (distance: {r['distance']:.4f})")
        click.echo(f"File: {r['file_path']}")
        click.echo(f"Metadata: {r['metadata']}")
        click.echo(f"{'='*60}")
        # Show first 500 chars of full content
        content = r['full_content']
        # if len(content) > 500:
        #     content = content[:500] + '...'
        click.echo(content)
        click.echo(f"\n{'=' * 60}")
        click.echo("")


@cli.command()
@click.option('--config', default=None, help='Path to config.yaml')
def stats(config):
    """Show collection statistics."""
    pipeline = Pipeline(config)
    pipeline._init_embeddings()

    for name in ['class_docs', 'prose_docs']:
        store = pipeline._get_store(name)
        click.echo(f"{name}: {store.count()} chunks")


@cli.command()
@click.option('--config', default=None, help='Path to config.yaml')
def reset(config):
    """Clear all indexed data."""
    from .config import load_config
    cfg = load_config(config)
    ChromaDBStore.delete_all_data(cfg['paths']['chromadb'])
    click.echo("All ChromaDB data deleted.")


if __name__ == '__main__':
    cli()
