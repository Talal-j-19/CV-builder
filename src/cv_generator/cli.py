import click
from .client import CVClient
from .compiler import CVCompiler
import os

@click.group()
def cli():
    """CV Generator CLI"""
    pass

@cli.command()
@click.argument("description")
@click.option("--output", "-o", default="cv.pdf", help="Output PDF filename")
@click.option("--latex-only", is_flag=True, help="Skip compilation")
def generate(description, output, latex_only):
    """Generate a CV from a description."""
    client = CVClient()
    click.echo("Generating CV content with Gemini...")
    latex = client.generate_cv(description)
    
    if latex_only:
        with open(output.replace(".pdf", ".tex"), "w", encoding="utf-8") as f:
            f.write(latex)
        click.echo(f"LaTeX saved to {output.replace('.pdf', '.tex')}")
        return

    click.echo("Compiling PDF...")
    compiler = CVCompiler()
    try:
        pdf_path, _ = compiler.compile_latex_to_pdf(latex, output_path=output)
        click.echo(f"Success! CV saved to {pdf_path}")
    except Exception as e:
        click.echo(f"Compilation failed: {e}", err=True)

if __name__ == "__main__":
    cli()
