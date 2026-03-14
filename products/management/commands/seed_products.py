"""Management command to scrape and seed products."""

from __future__ import annotations

from django.core.management.base import BaseCommand

from products.seed import seed_products_from_query


class Command(BaseCommand):
    """Run scraper pipeline and write results into Product table."""

    help = "Scrape products from configured sources and seed Product records."

    def add_arguments(self, parser):
        """Declare CLI options for query, sites, and fallback behavior."""

        parser.add_argument(
            "--query",
            default="wireless earbuds",
            help="Search query used by scrapers.",
        )
        parser.add_argument(
            "--sites",
            nargs="*",
            default=["amazon", "flipkart"],
            help="Site keys from scraper registry, e.g. amazon flipkart.",
        )
        parser.add_argument(
            "--limit-per-site",
            type=int,
            default=10,
            help="Maximum products to parse per website.",
        )
        parser.add_argument(
            "--no-dummy-fallback",
            action="store_true",
            help="Disable dummy fallback records when live scraping fails.",
        )

    def handle(self, *args, **options):
        """Execute scraping + upsert flow and print concise results."""

        query = options["query"]
        sites = options["sites"]
        limit = options["limit_per_site"]
        use_dummy_fallback = not options["no_dummy_fallback"]

        products = seed_products_from_query(
            query=query,
            sites=sites,
            limit_per_site=limit,
            use_dummy_fallback=use_dummy_fallback,
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: saved {len(products)} products for query '{query}'."
            )
        )
