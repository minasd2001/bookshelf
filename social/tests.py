from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from books.models import Book
from social import services
from social.models import Follow, Review
from social.recommendations import default_recommender


class RecommendationTests(TestCase):
    def test_rated_book_is_never_recommended(self):
        me = User.objects.create_user("me", password="pw")
        friend = User.objects.create_user("friend", password="pw")
        book_a = Book.objects.create(title="A", source_id=1)
        book_b = Book.objects.create(title="B", source_id=2)

        services.follow(me, friend)
        Review.objects.create(user=friend, book=book_a, rating=5)
        Review.objects.create(user=friend, book=book_b, rating=5)
        Review.objects.create(user=me, book=book_a, rating=4)   # I already rated A

        ids = [e["book"].pk for e in default_recommender().for_user(me)]

        self.assertNotIn(book_a.pk, ids)
        self.assertIn(book_b.pk, ids)


class ReviewPermissionTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="pw")
        self.bob = User.objects.create_user("bob", password="pw")
        self.book = Book.objects.create(title="A", source_id=1)
        Review.objects.create(user=self.bob, book=self.book, rating=3, text="bob's")

    def test_delete_only_touches_own_review(self):
        self.client.force_login(self.alice)
        self.client.post(reverse("review_delete", args=[self.book.pk]))
        self.assertTrue(Review.objects.filter(user=self.bob, book=self.book).exists())

    def test_save_does_not_change_someone_elses_review(self):
        self.client.force_login(self.alice)
        self.client.post(reverse("review_save", args=[self.book.pk]), {"rating": 5, "text": "hi"})
        bob_review = Review.objects.get(user=self.bob, book=self.book)
        self.assertEqual(bob_review.rating, 3)
        self.assertEqual(Review.objects.filter(book=self.book).count(), 2)

    def test_logged_out_user_cannot_post_review(self):
        self.client.post(reverse("review_save", args=[self.book.pk]), {"rating": 5})
        self.assertEqual(Review.objects.filter(book=self.book).count(), 1)


class FollowTests(TestCase):
    def test_service_refuses_self_follow(self):
        a = User.objects.create_user("a", password="pw")
        with self.assertRaises(ValueError):
            services.follow(a, a)
        self.assertEqual(Follow.objects.count(), 0)

    def test_database_also_refuses_self_follow(self):
        a = User.objects.create_user("a", password="pw")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Follow.objects.create(follower=a, followed=a)

        def test_following_twice_creates_one_row(self):
            a = User.objects.create_user("a", password="pw")
            b = User.objects.create_user("b", password="pw")
            services.follow(a, b)
            services.follow(a, b)
            self.assertEqual(Follow.objects.filter(follower=a, followed=b).count(), 1)


class RatingSummaryTests(TestCase):
    def test_average_and_percentages(self):
        book = Book.objects.create(title="A", source_id=1)
        for i, rating in enumerate([5, 5, 4, 2, 1]):
            user = User.objects.create_user(f"u{i}", password="pw")
            Review.objects.create(user=user, book=book, rating=rating)

        summary = services.rating_summary(book)

        self.assertEqual(summary["average"], 3.4)
        self.assertEqual(summary["total"], 5)
        self.assertEqual([bar["percent"] for bar in summary["bars"]], [40, 20, 0, 20, 20])

    def test_book_with_no_reviews(self):
        book = Book.objects.create(title="B", source_id=2)
        summary = services.rating_summary(book)
        self.assertIsNone(summary["average"])
        self.assertEqual(summary["total"], 0)