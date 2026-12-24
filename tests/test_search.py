from models.job_application import jobstatus                   # the status list
from services.application_service import ApplicationService   # the thing we are testing
from tests.factories import ApplicationFactory, UserFactory    # one-line test data


def test_search_paginates(app_context):                        # 25 rows, 10 per page
    user = UserFactory()
    ApplicationFactory.create_batch(25, user=user)             # 25 applications for one user
    page1 = ApplicationService.search(user.id, page=1, per_page=10)
    page3 = ApplicationService.search(user.id, page=3, per_page=10)
    assert page1.total == 25                                   # all rows are counted
    assert page1.pages == 3                                    # 25 rows at 10 per page is 3 pages
    assert len(page1.items) == 10
    assert len(page3.items) == 5                               # the last page is shorter


def test_search_page_past_the_end_is_empty(app_context):
    user = UserFactory()
    ApplicationFactory.create_batch(3, user=user)
    result = ApplicationService.search(user.id, page=9, per_page=10)
    assert result.items == []                                  # no error, just nothing
    assert result.total == 3                                   # the total is still right


def test_search_filters_by_company_text(app_context):          # partial and case-insensitive
    user = UserFactory()
    ApplicationFactory(user=user, company="Tata Consultancy")
    ApplicationFactory(user=user, company="Zoho")
    result = ApplicationService.search(user.id, company="tata")
    assert [a.company for a in result.items] == ["Tata Consultancy"]


def test_search_filters_by_status(app_context):
    user = UserFactory()
    ApplicationFactory(user=user, status=jobstatus.APPLIED)
    offer = ApplicationFactory(user=user, status=jobstatus.OFFER)
    result = ApplicationService.search(user.id, status="offer")
    assert [a.id for a in result.items] == [offer.id]


def test_search_never_returns_other_users_rows(app_context):   # the security rule
    mine = ApplicationFactory()
    ApplicationFactory()                                       # someone else's application
    result = ApplicationService.search(mine.user_id)
    assert [a.id for a in result.items] == [mine.id]


def test_search_caps_per_page_at_100(app_context):
    user = UserFactory()
    ApplicationFactory.create_batch(105, user=user)
    result = ApplicationService.search(user.id, per_page=500)  # asking for far too many
    assert len(result.items) == 100                            # the cap held