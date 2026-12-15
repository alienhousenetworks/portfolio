import re
from django.shortcuts import render
import json
from .models import (
    SiteConfiguration, HeroSection, ServiceModule, 
    BusinessTeamMember, ClientTicker, TacticalAdvantage, 
    Project, LabExperiment, AboutUs, HomeManifesto, ProcessStep, ClientLogo, Testimonial,
    TrainingIntroSection, Location, JobField
)



from django.shortcuts import render, get_object_or_404
from .models import (
    HeroSection, Service, BusinessTeamMember, 
    ClientTicker, TacticalAdvantage, Project, LabExperiment
)
from .forms import ContactForm

def _split_list(text):
    """Split a free-text list ("A, B / C") into clean, non-empty items."""
    if not text:
        return []
    items = re.split(r"[,/|\n]+", text)
    return [i.strip().rstrip('.').strip() for i in items if i.strip().rstrip('.').strip()]


def index(request):
    # Note: 'config' and 'all_services' are now handled by the context processor!
    # You only need to fetch data specific to the BODY of the index page.
    about_us = AboutUs.objects.all()
    manifestos = HomeManifesto.objects.filter(is_active=True)
    site_config = SiteConfiguration.objects.first()
    services = Service.objects.filter(is_active=True).prefetch_related('sub_services')
    hero = HeroSection.objects.first()
    team = BusinessTeamMember.objects.all()
    ticker_items = ClientTicker.objects.all()
    tactics = TacticalAdvantage.objects.all()
    process_steps = ProcessStep.objects.filter(is_active=True)
    projects = list(Project.objects.all())
    for project in projects:
        project.stack_list = _split_list(project.tech_stack)
    experiments = LabExperiment.objects.all()
    clients_logo = ClientLogo.objects.all()
    testimonials = Testimonial.objects.all()
    training_section = TrainingIntroSection.objects.first()
    contact_form = ContactForm()
    location = Location.objects.filter(is_active=True).first()

    context = {
        'hero': hero,
        'team': team,
        'ticker_items': ticker_items,
        'tactics': tactics,
        'process_steps': process_steps,
        'projects': projects,
        'experiments': experiments,
        'config': site_config,
        'services': services,
        "about_us" : about_us,
        "manifestos": manifestos,
        "client_logos" : clients_logo,
        "testimonials": testimonials,
        "training_section": training_section,
        "contact_form": contact_form,
        "location": location,
    }
    
    return render(request, 'core/index.html', context)

from django.shortcuts import render, get_object_or_404
from .models import Service, SiteConfiguration

# 1. The Dynamic Service Page
def service_detail(request, slug):
    # Fetch the specific service by the slug in the URL
    service = get_object_or_404(Service, slug=slug, is_active=True)
    
    # Fetch related config (for header/footer)
    config = SiteConfiguration.objects.first()
    
    # Get all services for the navigation menu
    all_services = Service.objects.filter(is_active=True)

    sub_services = list(
        service.sub_services.filter(is_active=True).prefetch_related('modules')
    )
    module_count = sum(len(sub.modules.all()) for sub in sub_services)

    # Plain comma-separated specs become chips; HTML specs are rendered as-is.
    specs = (service.technical_specs or '').strip()
    specs_is_html = '<' in specs
    tech_chips = [] if specs_is_html else _split_list(specs)

    advantages = [a for a in (service.advantage_1, service.advantage_2, service.advantage_3) if a]

    context = {
        'service': service,
        'sub_services': sub_services,
        'module_count': module_count,
        'tech_chips': tech_chips,
        'specs_is_html': specs_is_html,
        'advantages': advantages,
        'process_steps': ProcessStep.objects.filter(is_active=True)[:4],
        'other_services': all_services.exclude(pk=service.pk)[:6],
        'config': config,
        'all_services': all_services, # Required for the navbar dropdown
    }
    return render(request, 'core/service_detail.html', context)

# core/views.py
from django.shortcuts import render, get_object_or_404
from .models import AboutUsPage, SiteConfiguration

def about_us(request):
    """
    Fetch About Us page and its dynamic sections.
    """
    about_page = AboutUsPage.objects.prefetch_related('sections', 'gallery_images').first()
    sections = about_page.sections.all() if about_page else []

    site_config = SiteConfiguration.objects.first()
    team = BusinessTeamMember.objects.all()
    contact_form = ContactForm()

    context = {
        "about_page": about_page,
        "sections": sections,
        "config": site_config,
        "team": team,
        "contact_form": contact_form,
    }
    return render(request, "core/about_us.html", context)


def privacy_policy(request):
    """Public privacy policy page."""
    return render(request, "core/privacy.html", {
        "config": SiteConfiguration.objects.first(),
    })


from django.shortcuts import render, get_object_or_404, redirect
from .models import CompanyPage, AboutUsPage

# def company_page_detail(request, slug):
#     # Fetch the menu item
#     page = get_object_or_404(CompanyPage, slug=slug)

#     # If the page has an external URL, redirect
#     if page.url:
#         return redirect(page.url)

#     # Handle internal pages dynamically
#     # You can add more special cases if needed
#     template_name = f"company/{slug}.html"
#     context = {"page": page}

#     # Example: special handling for About Us page
#     if slug == "about-us":
#         about_page = AboutUsPage.objects.first()  # fetch AboutUs content
#         context["about_page"] = about_page

#     # Render the template if it exists, otherwise fallback to generic template
#     try:
#         return render(request, template_name, context)
#     except:
#         # Fallback to generic template with only title/content
#         return render(request, "company/generic_page.html", context)

def company_page_detail(request, slug):
    # SYSTEM UPGRADE: Use prefetch_related for a single object lookup to fetch relations in 1 query
    # instead of 3 (page + sections + ctas)
    try:
        page = CompanyPage.objects.prefetch_related('sections', 'ctas').get(slug=slug)
    except CompanyPage.DoesNotExist:
        # Check if it is a 'Service' page or 'About' page that might not be in CompanyPage model
        # For now, return 404
        from django.http import Http404
        raise Http404("Page not found")

    if page.url:
        return redirect(page.url)

    # Fetch sections and CTAs dynamically (now fetched from cache/prefetch)
    sections = page.sections.all()
    ctas = page.ctas.all()
    
    context = {
        "page": page,
        "sections": sections,
        "ctas": ctas,
        "client_logos": ClientLogo.objects.all(),  # optional
        "config": SiteConfiguration.objects.first()
    }

    # Render slug-specific template if exists, fallback to generic
    template_name = f"company/{slug}.html"
    try:
        return render(request, template_name, context)
    except:
        return render(request, "company/generic_page.html", context)


# ============================================================
# 10. CAREER VIEWS
# ============================================================

from .models import JobPost, JobField
from .forms import JobApplicationForm
from django.contrib import messages
from django.db.models import Q

def career_list(request):
    jobs = JobPost.objects.filter(is_active=True).order_by('-posted_at')
    config = SiteConfiguration.objects.first()

    q = request.GET.get('q')
    job_type = request.GET.get('type')
    field_id = request.GET.get('field')

    if q:
        jobs = jobs.filter(Q(title__icontains=q) | Q(description__icontains=q))
    if job_type:
        jobs = jobs.filter(job_type=job_type)
    if field_id:
        try:
            jobs = jobs.filter(field_id=int(field_id))
        except ValueError:
            pass
            
    fields = JobField.objects.all()

    context = {
        'jobs': jobs,
        'config': config,
        'fields': fields,
        'job_types': JobPost.JOB_TYPES,
        'current_q': q or '',
        'current_type': job_type or '',
        'current_field': field_id or '',
    }
    return render(request, 'core/career.html', context)

def job_detail(request, slug):
    job = get_object_or_404(JobPost, slug=slug, is_active=True)
    config = SiteConfiguration.objects.first()
    
    if request.method == 'POST':
        form = JobApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            application = form.save(commit=False)
            application.job = job
            application.save()
            messages.success(request, "Your application has been submitted successfully!")
            return redirect('job_detail', slug=slug)
        else:
            messages.error(request, "There was an error with your submission. Please check the form.")
    else:
        form = JobApplicationForm()

    context = {
        'job': job,
        'form': form,
        'config': config,
    }
    return render(request, 'core/job_detail.html', context)

from django.http import JsonResponse
from .forms import ContactForm

def contact_submit(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            return JsonResponse({'success': True, 'message': 'TRANSMISSION RECEIVED. WE WILL RESPOND SHORTLY.'})
        else:
            return JsonResponse({'success': False, 'errors': form.errors}, status=400)
    return JsonResponse({'success': False, 'message': 'Invalid request method.'}, status=405)


# ============================================================
# 11. INDUSTRY TRAINING VIEWS
# ============================================================

from .models import TrainingField, TrainingSubField, TrainingPackage, ReferralCode, TrainingEnrollment
from .forms import TrainingEnrollmentForm

def training_list(request):
    """
    Displays all training fields and their associated sub-fields.
    """
    fields = TrainingField.objects.filter(is_active=True).prefetch_related('sub_fields')
    context = {
        'fields': fields,
        'config': SiteConfiguration.objects.first(),
    }
    return render(request, 'core/training_list.html', context)

def training_subfield_detail(request, slug):
    """
    Displays tiered packages for a selected sub-field.
    """
    sub_field = get_object_or_404(TrainingSubField, slug=slug, is_active=True)
    packages = sub_field.packages.all().order_by('price')
    context = {
        'sub_field': sub_field,
        'packages': packages,
        'config': SiteConfiguration.objects.first(),
    }
    return render(request, 'core/training_packages.html', context)

from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse, JsonResponse
from django.db.models import Sum, Q
import razorpay

def get_razorpay_keys(site_config=None):
    if not site_config:
        site_config = SiteConfiguration.objects.first()
    key_id = site_config.razorpay_key_id if site_config and site_config.razorpay_key_id else settings.RAZORPAY_KEY_ID
    key_secret = site_config.razorpay_key_secret if site_config and site_config.razorpay_key_secret else settings.RAZORPAY_KEY_SECRET
    return key_id, key_secret

def training_enroll(request, package_id):
    """
    Handles student enrollment, calculates prices, creates Razorpay Order,
    and forwards to the payment page.
    """
    package = get_object_or_404(TrainingPackage, id=package_id)
    sub_field = package.sub_field
    field = sub_field.field
    
    if request.method == 'POST':
        form = TrainingEnrollmentForm(request.POST)
        if form.is_valid():
            enrollment = form.save(commit=False)
            
            referral = form.cleaned_data['referral_code_text']
            enrollment.package = package
            enrollment.sub_field = sub_field
            enrollment.field = field
            enrollment.referral_code = referral
            
            # Pricing logic snapshot
            enrollment.original_price = package.price
            discount = (package.price * referral.discount_percentage) / 100
            enrollment.discount_applied = discount
            enrollment.final_price = package.price - discount
            enrollment.payment_status = 'PENDING'
            enrollment.save()
            
            # Initialize Razorpay and create order
            site_config = SiteConfiguration.objects.first()
            key_id, key_secret = get_razorpay_keys(site_config)
            client = razorpay.Client(auth=(key_id, key_secret))
            amount_in_paisa = int(enrollment.final_price * 100)
            
            try:
                razorpay_order = client.order.create(dict(
                    amount=amount_in_paisa,
                    currency='INR',
                    payment_capture='1'
                ))
                enrollment.razorpay_order_id = razorpay_order['id']
                enrollment.save()
                
                context = {
                    'enrollment': enrollment,
                    'razorpay_order_id': razorpay_order['id'],
                    'razorpay_amount': amount_in_paisa,
                    'razorpay_key_id': key_id,
                    'config': site_config,
                }
                return render(request, 'core/training_payment.html', context)
            except Exception as e:
                messages.error(request, f"Error generating payment link: {str(e)}")
                return render(request, 'core/training_failed.html', {'error': str(e)})
        else:
            messages.error(request, "Form submission details are invalid. Please verify.")
    else:
        form = TrainingEnrollmentForm(initial={
            'field': field,
            'sub_field': sub_field,
            'package': package
        })
    
    context = {
        'form': form,
        'package': package,
        'config': SiteConfiguration.objects.first(),
    }
    return render(request, 'core/training_enrollment.html', context)

@csrf_exempt
def training_payment_callback(request):
    """
    Handles payment verification callback from Razorpay.
    """
    if request.method == 'POST':
        payment_id = request.POST.get('razorpay_payment_id', '')
        order_id = request.POST.get('razorpay_order_id', '')
        signature = request.POST.get('razorpay_signature', '')
        
        try:
            enrollment = TrainingEnrollment.objects.get(razorpay_order_id=order_id)
            
            # Verify signature
            key_id, key_secret = get_razorpay_keys()
            client = razorpay.Client(auth=(key_id, key_secret))
            params_dict = {
                'razorpay_order_id': order_id,
                'razorpay_payment_id': payment_id,
                'razorpay_signature': signature
            }
            client.utility.verify_payment_signature(params_dict)
            
            # Update to Completed/Paid
            enrollment.razorpay_payment_id = payment_id
            enrollment.razorpay_signature = signature
            enrollment.payment_status = 'COMPLETED'
            enrollment.save()
            
            # Track referral usage now that payment succeeded
            if enrollment.referral_code:
                enrollment.referral_code.usage_count += 1
                enrollment.referral_code.save()
                
            messages.success(request, f"Payment verified successfully! Welcome to the course, {enrollment.full_name}.")
            return render(request, 'core/training_success.html', {'enrollment': enrollment})
            
        except Exception as e:
            try:
                enrollment = TrainingEnrollment.objects.get(razorpay_order_id=order_id)
                enrollment.payment_status = 'FAILED'
                enrollment.save()
            except Exception:
                pass
            messages.error(request, f"Payment verification failed: {str(e)}")
            return render(request, 'core/training_failed.html', {'error': str(e)})
            
    return HttpResponse("Invalid request method", status=400)

def validate_referral(request):
    """
    AJAX view to validate referral code and return calculated discount.
    """
    code_text = request.GET.get('code')
    package_id = request.GET.get('package_id')
    
    try:
        code_obj = ReferralCode.objects.get(code=code_text, is_active=True)
        package = TrainingPackage.objects.get(id=package_id)
        
        discount = (package.price * code_obj.discount_percentage) / 100
        final_price = package.price - discount
        
        return JsonResponse({
            'valid': True,
            'discount_percent': float(code_obj.discount_percentage),
            'discount_amount': float(discount),
            'final_price': float(final_price)
        })
    except (ReferralCode.DoesNotExist, TrainingPackage.DoesNotExist):
        return JsonResponse({'valid': False, 'message': 'Invalid or inactive referral code.'})

@staff_member_required
def lms_dashboard(request):
    """
    LMS dashboard view, accessible only by staff side users.
    Allows managing status and viewing enrollments.
    """
    enrollments_list = TrainingEnrollment.objects.select_related('field', 'sub_field', 'package').all()
    
    # Search
    q_search = request.GET.get('search', '').strip()
    if q_search:
        enrollments_list = enrollments_list.filter(
            Q(full_name__icontains=q_search) |
            Q(email__icontains=q_search) |
            Q(phone__icontains=q_search)
        )
        
    # Filter
    status_filter = request.GET.get('status', '').strip()
    if status_filter:
        enrollments_list = enrollments_list.filter(payment_status=status_filter)
        
    # Stats
    total_enrolled = enrollments_list.count()
    total_paid = enrollments_list.filter(payment_status='COMPLETED').count()
    total_revenue = enrollments_list.filter(payment_status='COMPLETED').aggregate(Sum('final_price'))['final_price__sum'] or 0.00
    total_pending = enrollments_list.filter(payment_status='PENDING').count()
    
    context = {
        'enrollments': enrollments_list,
        'search': q_search,
        'status_filter': status_filter,
        'total_enrolled': total_enrolled,
        'total_paid': total_paid,
        'total_revenue': total_revenue,
        'total_pending': total_pending,
        'config': SiteConfiguration.objects.first(),
    }
    return render(request, 'core/lms_dashboard.html', context)

@staff_member_required
def update_enrollment_status(request, pk):
    """
    AJAX view to update enrollment payment status.
    """
    if request.method == 'POST':
        enrollment = get_object_or_404(TrainingEnrollment, id=pk)
        new_status = request.POST.get('status', '').strip()
        if new_status in ['PENDING', 'COMPLETED', 'FAILED']:
            enrollment.payment_status = new_status
            enrollment.save()
            return JsonResponse({'status': 'success', 'message': 'Status updated successfully'})
        return JsonResponse({'status': 'error', 'message': 'Invalid status'}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)


# ============================================================
# SEO / GEO / AEO ENDPOINTS (robots.txt, sitemap.xml, llms.txt)
# ============================================================
from django.http import HttpResponse
from django.urls import reverse
from xml.sax.saxutils import escape as xml_escape


def robots_txt(request):
    base = f"{request.scheme}://{request.get_host()}"
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /api/",
        "",
        "# Explicitly allow AI search & citation crawlers (GEO / AEO)",
        "User-agent: GPTBot",
        "Allow: /",
        "User-agent: ChatGPT-User",
        "Allow: /",
        "User-agent: PerplexityBot",
        "Allow: /",
        "User-agent: ClaudeBot",
        "Allow: /",
        "User-agent: Google-Extended",
        "Allow: /",
        "",
        f"Sitemap: {base}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


def sitemap_xml(request):
    base = f"{request.scheme}://{request.get_host()}"
    urls = [
        (reverse('index'), 'weekly', '1.0'),
        (reverse('about_us'), 'monthly', '0.8'),
        (reverse('training_list'), 'weekly', '0.8'),
        (reverse('career_list'), 'weekly', '0.7'),
        (reverse('privacy_policy'), 'yearly', '0.3'),
    ]
    for svc in Service.objects.filter(is_active=True):
        urls.append((reverse('service_detail', kwargs={'slug': svc.slug}), 'weekly', '0.9'))
    for job in JobPost.objects.filter(is_active=True):
        urls.append((reverse('job_detail', kwargs={'slug': job.slug}), 'weekly', '0.6'))
    for page in CompanyPage.objects.filter(is_active=True):
        if not page.url:
            urls.append((reverse('company_page_detail', kwargs={'slug': page.slug}), 'monthly', '0.7'))
    for tsf in TrainingSubField.objects.filter(is_active=True):
        urls.append((reverse('training_subfield_detail', kwargs={'slug': tsf.slug}), 'weekly', '0.7'))

    entries = []
    for path, freq, prio in urls:
        loc = xml_escape(f"{base}{path}")
        entries.append(
            f"  <url><loc>{loc}</loc><changefreq>{freq}</changefreq><priority>{prio}</priority></url>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")


def llms_txt(request):
    base = f"{request.scheme}://{request.get_host()}"
    cfg = SiteConfiguration.objects.first()
    services = Service.objects.filter(is_active=True).prefetch_related('sub_services')
    experiments = LabExperiment.objects.all()

    lines = [
        f"# {cfg.site_name if cfg else 'AlienHouse Networks'}",
        "",
        f"> {cfg.meta_description if (cfg and cfg.meta_description) else 'AI, custom software development, digital growth (SEO, GEO, AEO, CRO), and technical recruitment company.'}",
        "",
        "## Contact & Location",
        f"- Website: {base}/",
        f"- Email: {cfg.email if cfg else 'connect@alienhousenetworks.com'}",
        f"- Phone: {cfg.phone if cfg else '+91 9899922472'}",
        f"- Office: {cfg.address if cfg else '704, 7th Floor, Palm Court, MG Road, Sector 16, Gurugram, Haryana 122007, India'}",
        "",
        "## Services",
    ]
    for svc in services:
        lines.append(f"- [{svc.name}]({base}{reverse('service_detail', kwargs={'slug': svc.slug})}): {svc.short_description}")
        for sub in svc.sub_services.filter(is_active=True):
            lines.append(f"  - {sub.name}: {sub.description[:160]}")

    if experiments.exists():
        lines.append("")
        lines.append("## Research & Development")
        for exp in experiments:
            lines.append(f"- {exp.title}: {exp.description[:200]}")

    lines.extend([
        "",
        "## Key Pages",
        f"- [Home]({base}/)",
        f"- [About Us]({base}{reverse('about_us')})",
        f"- [Industry Training]({base}{reverse('training_list')})",
        f"- [Careers]({base}{reverse('career_list')})",
        f"- [Sitemap]({base}/sitemap.xml)",
    ])
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")
