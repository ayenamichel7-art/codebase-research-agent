from django.test import TestCase
from .models import Repository

class RepositoryModelTest(TestCase):
    def test_repository_creation(self):
        repo = Repository.objects.create(
            url="https://github.com/test/repo",
            name="test-repo"
        )
        self.assertEqual(repo.name, "test-repo")
        self.assertEqual(str(repo), "test-repo")
