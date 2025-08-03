from django.db import models
from django.utils.timezone import now
from django.contrib.auth.models import User
import random

class Paper(models.Model):
    title = models.CharField(max_length=200)
    abstract = models.TextField()
    file = models.FileField(upload_to='papers/')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    reviewer_comment = models.TextField(blank=True, null=True)
    review_score = models.IntegerField(blank=True, null=True)
    plagiarism_score = models.IntegerField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=[('Pending', 'Pending'), ('Accepted', 'Accepted'), ('Rejected', 'Rejected')],
        default='Pending'
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return self.title

def check_plagiarism(self):
        self.plagiarism_score = random.randint(5, 95)  # simulate similarity %
        self.save()
        
class Review(models.Model):
    paper = models.ForeignKey(Paper, on_delete=models.CASCADE, related_name='reviews')
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE)
    comment = models.TextField()
    score = models.IntegerField()
    reviewed_at = models.DateTimeField(default=now)

    def __str__(self):
        return f"{self.reviewer.username} - {self.paper.title}"
