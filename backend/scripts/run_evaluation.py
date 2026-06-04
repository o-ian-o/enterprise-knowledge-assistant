import os
import django
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from evaluation.baseline_comparison import ComparisonRunner

def run_evaluation():
    questions = [
        {"question": "How many days of PTO do I get?", "expected_answer": "15 days of paid vacation and 10 days of sick leave."},
        {"question": "What is the policy on password length?", "expected_answer": "Passwords must be at least 14 characters long."},
        {"question": "Can I use SMS for MFA?", "expected_answer": "No, SMS-based MFA is prohibited."},
        {"question": "When are performance reviews done?", "expected_answer": "Bi-annually: mid-year check-ins in June and annual reviews in December."},
        {"question": "What days must I be in the office?", "expected_answer": "Tuesdays and Thursdays."}
    ]
    
    print("Starting evaluation (TF-IDF vs RAG)...")
    runner = ComparisonRunner(questions)
    run_id = runner.run_comparison()
    print(f"Evaluation complete! Run ID: {run_id}")
    
    from evaluation.models import EvaluationRun
    run = EvaluationRun.objects.get(id=run_id)
    print(f"Results:")
    print(f"- Faithfulness: {run.avg_faithfulness:.2f}")
    print(f"- Relevancy: {run.avg_relevancy:.2f}")
    print(f"- Hallucination: {run.avg_hallucination_score:.2f}")
    print(f"- Context Precision: {run.avg_context_precision:.2f}")
    
if __name__ == '__main__':
    run_evaluation()
