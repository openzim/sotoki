from bs4 import BeautifulSoup
from jinja2 import Environment, PackageLoader

from sotoki.renderer import ListPaginator


def test_pagination_includes_current_page_and_neighbors():
    page = ListPaginator(list(range(50)), per_page=1).page(25)
    env = Environment(loader=PackageLoader("sotoki"), autoescape=True)
    template = env.get_template("pagination.html")
    html = template.render(page_obj=page, target="questions", to_root="")
    pager = BeautifulSoup(html, "html.parser")

    assert [item.text for item in pager.select(".is-selected")] == ["25"]
    assert pager.find("a", href="questions_page=23")
    assert pager.find("a", href="questions_page=27")
