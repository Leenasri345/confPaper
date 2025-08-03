import os
import io
import json
import zipfile
from django.http import HttpResponse
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from .forms import PaperForm, UserRegisterForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from .models import Paper, Review
from django.db.models import Q
from django.contrib.auth.views import LoginView
from django.contrib.auth import login, logout
from django.utils.timezone import localtime
from django.core.mail import send_mail
from django.db.models import Count, Avg
from collections import defaultdict
from datetime import datetime

class CustomLoginView(LoginView):
    template_name = 'conference/login.html'


def home(request):
    return render(request, 'conference/home.html')

def is_admin(user):
    return user.is_superuser

def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # Auto-login after registration
            return redirect('submit_paper')
    else:
        form = UserRegisterForm()
    return render(request, 'conference/register.html', {'form': form})

def user_logout(request):
    logout(request)
    return redirect('home')

def paper_receipt(request, paper_id):
    paper = get_object_or_404(Paper, id=paper_id, author=request.user)
    return render(request, 'conference/paper_receipt.html', {'paper': paper})

@login_required
def submit_paper(request):
    # Temporarily disabled submission deadline check
    # from django.utils.timezone import now
    # if now() > settings.SUBMISSION_DEADLINE:
    #     return render(request, 'conference/submissions_closed.html', {'deadline': settings.SUBMISSION_DEADLINE})

    if request.method == 'POST':
        form = PaperForm(request.POST, request.FILES)
        if form.is_valid():
            paper = form.save(commit=False)
            paper.author = request.user
            paper.save()
            #paper.check_plagiarism()
            messages.success(request, "✅ Your paper has been submitted successfully!")
            return redirect('submit_paper')  # reload page after submission
    else:
        form = PaperForm()
    return render(request, 'conference/submit_paper.html', {'form': form})

@login_required
def my_papers(request):
    papers = Paper.objects.filter(author=request.user)
    return render(request, 'conference/my_papers.html', {'papers': papers})

@staff_member_required
def review_papers(request):
    query = request.GET.get('q')
    status = request.GET.get('status')

    papers = Paper.objects.all()

    if query:
        papers = papers.filter(
            Q(title__icontains=query) |
            Q(author__username__icontains=query)
        )

    if status and status != "All":
        papers = papers.filter(status=status)

    papers = papers.order_by('-submitted_at')

    return render(request, 'conference/review_papers.html', {
        'papers': papers,
        'query': query,
        'status': status if status else "All"
    })

@staff_member_required
def accept_paper(request, paper_id):
    paper = Paper.objects.get(id=paper_id)
    paper.status = 'Accepted'
    paper.save()
    return redirect('review_papers')

@staff_member_required
def reject_paper(request, paper_id):
    paper = Paper.objects.get(id=paper_id)
    paper.status = 'Rejected'
    paper.save()
    return redirect('review_papers')

@staff_member_required
def review_action(request, paper_id):
    paper = Paper.objects.get(id=paper_id)
    
    if request.method == 'POST':
        comment = request.POST.get('comment')
        score = request.POST.get('score')
        action = request.POST.get('action')

        Review.objects.create(
            paper=paper,
            reviewer=request.user,
            comment=comment,
            score=int(score),
            reviewed_at=now()
        )
        
        paper.reviewer_comment = comment
        paper.review_score = int(score) if score else None
        
        if action == 'accept':
            paper.status = 'Accepted'
        elif action == 'reject':
            paper.status = 'Rejected'
        
        paper.reviewed_at = now()
        paper.save()

        submission_time = localtime(paper.submitted_at).strftime("%d-%m-%Y %I:%M %p")
        review_time = localtime(now()).strftime("%d-%m-%Y %I:%M %p")

        # ✅ Send Email Notification to Author
        subject = f"Your paper '{paper.title}' has been {paper.status}"
        message = f"""
Hello {paper.author.username},

Your paper titled "{paper.title}" has been {paper.status.lower()} by the reviewer.

Comment from reviewer:
"{paper.reviewer_comment}"

🕒 Submitted Time (IST): {submission_time}
🕓 Reviewed Time (IST): {review_time}

Thank you,
Conference Review System
"""
        send_mail(
            subject,
            message,
            'youremail@gmail.com',  
            [paper.author.email],  
            fail_silently=False,
        )

    return redirect('review_papers')

@staff_member_required
def download_all_papers(request):
    # Create in-memory zip file
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as zip_file:
        papers = Paper.objects.all()
        for paper in papers:
            if paper.file:
                file_path = paper.file.path
                file_name = os.path.basename(file_path)
                zip_file.write(file_path, arcname=file_name)

    buffer.seek(0)
    
    # Send zip file as HTTP response
    response = HttpResponse(buffer, content_type='application/zip')
    response['Content-Disposition'] = 'attachment; filename="all_papers.zip"'
    return response

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    submissions_by_day = defaultdict(int)
    for paper in Paper.objects.all():
        day = localtime(paper.submitted_at).strftime("%Y-%m-%d")
        submissions_by_day[day] += 1

    sorted_submissions = dict(sorted(submissions_by_day.items()))

    accepted = Paper.objects.filter(status='accepted').count()
    rejected = Paper.objects.filter(status='rejected').count()
    pending = Paper.objects.filter(status='pending').count()

    reviewer_data = Review.objects.values('reviewer__username').annotate(count=Count('id')).order_by('-count')
    reviewer_names = [r['reviewer__username'] for r in reviewer_data]
    reviewer_counts = [r['count'] for r in reviewer_data]

    return render(request, 'conference/admin_dashboard.html', {
        'submissions_by_day_keys': json.dumps(list(sorted_submissions.keys())),
        'submissions_by_day_values': json.dumps(list(sorted_submissions.values())),
        'acceptance_counts_json': json.dumps([accepted, rejected, pending]),
        'reviewer_names_json': json.dumps(reviewer_names),
        'reviewer_counts_json': json.dumps(reviewer_counts),
    })

@login_required
def submit_review(request, paper_id):
    paper = get_object_or_404(Paper, id=paper_id)

    if request.method == 'POST':
        score = request.POST.get('score')
        comment = request.POST.get('comment')

        Review.objects.create(
            paper=paper,
            reviewer=request.user,
            score=score,
            comment=comment,
        )

        return redirect('review_papers')  # or wherever you want

    return render(request, 'conference/submit_review.html', {'paper': paper})