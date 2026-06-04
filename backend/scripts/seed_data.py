import os
import django
import sys

# Setup Django environment
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth import get_user_model
from documents.models import Document
from documents.views import DocumentViewSet
from django.core.files.base import ContentFile
import time

User = get_user_model()

def seed_data():
    print("Starting data seeding process...")
    
    # 1. Create superuser if it doesn't exist
    email = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'admin@example.com')
    username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'admin')
    password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', 'admin123')
    
    user, created = User.objects.get_or_create(email=email, defaults={'username': username})
    if created:
        user.set_password(password)
        user.is_staff = True
        user.is_superuser = True
        user.save()
        print(f"Created superuser: {email}")
    else:
        print(f"Superuser {email} already exists.")

    # 2. Upload sample documents
    sample_docs_dir = os.path.join(os.path.dirname(__file__), 'sample_docs')
    if not os.path.exists(sample_docs_dir):
        print(f"Sample docs directory not found: {sample_docs_dir}")
        return

    viewset = DocumentViewSet()
    
    for filename in os.listdir(sample_docs_dir):
        if not filename.endswith('.md') and not filename.endswith('.txt'):
            continue
            
        file_path = os.path.join(sample_docs_dir, filename)
        title = filename.replace('_', ' ').replace('.md', '').replace('.txt', '').title()
        
        # Check if already exists
        if Document.objects.filter(title=title, user=user).exists():
            print(f"Document '{title}' already exists. Skipping.")
            continue
            
        print(f"Processing document: {title}...")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        file_obj = ContentFile(content.encode('utf-8'), name=filename)
        
        document = Document.objects.create(
            user=user,
            title=title,
            description=f"Sample document: {title}",
            file_type='md',
            original_file=file_obj,
            status='processing'
        )
        
        # We call the internal _process_document method directly for simplicity in the script
        try:
            # Re-open file object for the parser
            file_obj.open()
            viewset._process_document(document, file_obj)
            print(f"✅ Successfully processed and embedded: {title}")
        except Exception as e:
            print(f"❌ Failed to process {title}: {e}")
            
    print("Seeding complete!")

if __name__ == '__main__':
    seed_data()
