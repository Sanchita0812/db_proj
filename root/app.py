from flask import Flask, render_template, request, redirect, url_for, session, flash
from models import db, Admin, Company, Student, PlacementDrive, Application
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///placement.db'
app.config['SECRET_KEY'] = 'chocolate'

db.init_app(app)

with app.app_context():
    db.create_all()
    if not Admin.query.filter_by(username='admin').first():
        admin = Admin(username='admin', password=generate_password_hash('admin123'))
        db.session.add(admin)
        db.session.commit()
    if not Company.query.filter_by(email='company@example.com').first():
        company = Company(name='Example Company', email='company@example.com', password=generate_password_hash('company123'), industry='Tech', is_approved=True)
        db.session.add(company)
        db.session.commit()
    if not Student.query.filter_by(email='student@example.com').first():
        student = Student(name='Example Student', email='student@example.com', password=generate_password_hash('student123'), skills='Python, Java')
        db.session.add(student)
        db.session.commit()

#home routing
@app.route('/')
def home():
    return render_template('home.html')

#admin login logic
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password, password):
            session['user_id'] = admin.id
            session['role'] = 'admin'
            return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials')
    return render_template('admin/login.html')

#company register and login logic
@app.route('/company/register', methods=['GET', 'POST'])
def company_register():
    if request.method == 'POST':
        existing = Company.query.filter_by(email=request.form['email']).first()
        if existing:
            flash('Email already registered')
            return redirect(url_for('company_register'))
        company = Company(
            name=request.form['name'],
            email=request.form['email'],
            password=generate_password_hash(request.form['password']),
            industry=request.form['industry']
        )
        db.session.add(company)
        db.session.commit()
        flash('Registered! Wait for admin approval.')
        return redirect(url_for('company_login'))
    return render_template('company/register.html')

@app.route('/company/login', methods=['GET', 'POST'])
def company_login():
    if request.method == 'POST':
        company = Company.query.filter_by(email=request.form['email']).first()
        if not company or not check_password_hash(company.password, request.form['password']):
            flash('Invalid credentials')
        elif not company.is_approved:
            flash('Your account is pending admin approval')
        elif company.is_blacklisted:
            flash('Your account has been blacklisted')
        else:
            session['user_id'] = company.id
            session['role'] = 'company'
            return redirect(url_for('company_dashboard'))
    return render_template('company/login.html')

#student registration and login logic
@app.route('/student/register', methods=['GET', 'POST'])
def student_register():
    if request.method == 'POST':
        existing = Student.query.filter_by(email=request.form['email']).first()
        if existing:
            flash('Email already registered')
            return redirect(url_for('student_register'))
        student = Student(
            name=request.form['name'],
            email=request.form['email'],
            password=generate_password_hash(request.form['password']),
            skills=request.form['skills']
        )
        db.session.add(student)
        db.session.commit()
        flash('Registered successfully! Please login.')
        return redirect(url_for('student_login'))
    return render_template('student/register.html')

@app.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        student = Student.query.filter_by(email=request.form['email']).first()
        if not student or not check_password_hash(student.password, request.form['password']):
            flash('Invalid credentials')
        elif student.is_blacklisted:
            flash('Your account has been blacklisted')
        else:
            session['user_id'] = student.id
            session['role'] = 'student'
            return redirect(url_for('student_dashboard'))
    return render_template('student/login.html')

#logging out logic 
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# ─── ADMIN DASHBOARD ────────────────────────────────
@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    
    total_students = Student.query.count()
    total_companies = Company.query.count()
    total_drives = PlacementDrive.query.count()
    total_applications = Application.query.count()

    pending_companies = Company.query.filter_by(is_approved=False, is_blacklisted=False).all()
    pending_drives = PlacementDrive.query.filter_by(is_approved=False).all()

    return render_template('admin/dashboard.html',
        total_students=total_students,
        total_companies=total_companies,
        total_drives=total_drives,
        total_applications=total_applications,
        pending_companies=pending_companies,
        pending_drives=pending_drives
    )

#approving/rejecting companies logic
@app.route('/admin/company/approve/<int:id>')
def approve_company(id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    company = Company.query.get_or_404(id)
    company.is_approved = True
    db.session.commit()
    flash(f'{company.name} has been approved.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/company/reject/<int:id>')
def reject_company(id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    company = Company.query.get_or_404(id)
    db.session.delete(company)
    db.session.commit()
    flash('Company rejected and removed.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/company/blacklist/<int:id>')
def blacklist_company(id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    company = Company.query.get_or_404(id)
    company.is_blacklisted = True
    db.session.commit()
    flash(f'{company.name} has been blacklisted.')
    return redirect(url_for('admin_companies'))

#approving/rejecting drives logic
@app.route('/admin/drive/approve/<int:id>')
def approve_drive(id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    drive = PlacementDrive.query.get_or_404(id)
    drive.is_approved = True
    db.session.commit()
    flash(f'Drive "{drive.title}" has been approved.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/drive/reject/<int:id>')
def reject_drive(id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    drive = PlacementDrive.query.get_or_404(id)
    db.session.delete(drive)
    db.session.commit()
    flash('Drive rejected and removed.')
    return redirect(url_for('admin_dashboard'))

#viewing all students logic
@app.route('/admin/students')
def admin_students():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    search = request.args.get('search', '')
    if search:
        students = Student.query.filter(
            Student.name.ilike(f'%{search}%') |
            Student.email.ilike(f'%{search}%')
        ).all()
    else:
        students = Student.query.all()
    return render_template('admin/students.html', students=students, search=search)

@app.route('/admin/student/blacklist/<int:id>')
def blacklist_student(id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    student = Student.query.get_or_404(id)
    student.is_blacklisted = True
    db.session.commit()
    flash(f'{student.name} has been blacklisted.')
    return redirect(url_for('admin_students'))

@app.route('/admin/student/delete/<int:id>')
def delete_student(id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    flash('Student deleted.')
    return redirect(url_for('admin_students'))

#viewing all companies logic
@app.route('/admin/companies')
def admin_companies():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    search = request.args.get('search', '')
    if search:
        companies = Company.query.filter(
            Company.name.ilike(f'%{search}%') |
            Company.industry.ilike(f'%{search}%')
        ).all()
    else:
        companies = Company.query.all()
    return render_template('admin/companies.html', companies=companies, search=search)

@app.route('/admin/company/delete/<int:id>')
def delete_company(id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    company = Company.query.get_or_404(id)
    db.session.delete(company)
    db.session.commit()
    flash('Company deleted.')
    return redirect(url_for('admin_companies'))

#viewing all drives logic
@app.route('/admin/drives')
def admin_drives():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    drives = PlacementDrive.query.all()
    return render_template('admin/drives.html', drives=drives)

#company dashboard logic
@app.route('/company/dashboard')
def company_dashboard():
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    company = Company.query.get(session['user_id'])
    drives = PlacementDrive.query.filter_by(company_id=company.id).all()
    total_applications = Application.query.join(PlacementDrive).filter(
        PlacementDrive.company_id == company.id
    ).count()
    return render_template('company/dashboard.html',
        company=company,
        drives=drives,
        total_applications=total_applications
    )

#creating drive logic
@app.route('/company/drive/create', methods=['GET', 'POST'])
def create_drive():
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    if request.method == 'POST':
        drive = PlacementDrive(
            title=request.form['title'],
            description=request.form['description'],
            required_skills=request.form['required_skills'],
            salary=request.form['salary'],
            company_id=session['user_id']
        )
        db.session.add(drive)
        db.session.commit()
        flash('Drive created! Waiting for admin approval.')
        return redirect(url_for('company_dashboard'))
    return render_template('company/create_drive.html')

#editing drive logic
@app.route('/company/drive/edit/<int:id>', methods=['GET', 'POST'])
def edit_drive(id):
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.company_id != session['user_id']:
        flash('Unauthorized.')
        return redirect(url_for('company_dashboard'))
    if request.method == 'POST':
        drive.title = request.form['title']
        drive.description = request.form['description']
        drive.required_skills = request.form['required_skills']
        drive.salary = request.form['salary']
        db.session.commit()
        flash('Drive updated successfully.')
        return redirect(url_for('company_dashboard'))
    return render_template('company/edit_drive.html', drive=drive)

#closing drive logic
@app.route('/company/drive/close/<int:id>')
def close_drive(id):
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.company_id != session['user_id']:
        flash('Unauthorized.')
        return redirect(url_for('company_dashboard'))
    drive.is_active = False
    db.session.commit()
    flash('Drive closed.')
    return redirect(url_for('company_dashboard'))

@app.route('/company/drive/delete/<int:id>')
def delete_drive(id):
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.company_id != session['user_id']:
        flash('Unauthorized.')
        return redirect(url_for('company_dashboard'))
    db.session.delete(drive)
    db.session.commit()
    flash('Drive deleted.')
    return redirect(url_for('company_dashboard'))

#viewing applications for a drive logic
@app.route('/company/drive/<int:id>/applications')
def drive_applications(id):
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    drive = PlacementDrive.query.get_or_404(id)
    if drive.company_id != session['user_id']:
        flash('Unauthorized.')
        return redirect(url_for('company_dashboard'))
    applications = Application.query.filter_by(drive_id=id).all()
    return render_template('company/applications.html', drive=drive, applications=applications)

#updating application status logic
@app.route('/company/application/update/<int:id>', methods=['POST'])
def update_application_status(id):
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    application = Application.query.get_or_404(id)
    application.status = request.form['status']
    db.session.commit()
    flash('Application status updated.')
    return redirect(url_for('drive_applications', id=application.drive_id))

#student dash features
@app.route('/student/dashboard')
def student_dashboard():
    if session.get('role') != 'student':
        return redirect(url_for('student_login'))
    student = Student.query.get(session['user_id'])
    approved_drives = PlacementDrive.query.filter_by(is_approved=True, is_active=True).all()
    my_applications = Application.query.filter_by(student_id=student.id).all()
    applied_drive_ids = [app.drive_id for app in my_applications]

   
    notifications = [app for app in my_applications if app.status != 'Applied']

    return render_template('student/dashboard.html',
        student=student,
        drives=approved_drives,
        my_applications=my_applications,
        applied_drive_ids=applied_drive_ids,
        notifications=notifications
    )

#profile changing
@app.route('/student/profile/edit', methods=['GET', 'POST'])
def edit_student_profile():
    if session.get('role') != 'student':
        return redirect(url_for('student_login'))
    student = Student.query.get(session['user_id'])
    if request.method == 'POST':
        student.name = request.form['name']
        student.skills = request.form['skills']

        #resume uploading
        if 'resume' in request.files:
            file = request.files['resume']
            if file.filename != '':
                import os
                filename = f"resume_{student.id}_{file.filename}"
                file.save(os.path.join('static/uploads', filename))
                student.resume = filename

        db.session.commit()
        flash('Profile updated successfully.')
        return redirect(url_for('student_dashboard'))
    return render_template('student/edit_profile.html', student=student)

#applying for a placement drive
@app.route('/student/apply/<int:drive_id>')
def apply_drive(drive_id):
    if session.get('role') != 'student':
        return redirect(url_for('student_login'))
    student_id = session['user_id']

    #how we are preventing duplicates
    existing = Application.query.filter_by(
        student_id=student_id,
        drive_id=drive_id
    ).first()
    if existing:
        flash('You have already applied for this drive.')
        return redirect(url_for('student_dashboard'))

    drive = PlacementDrive.query.get_or_404(drive_id)
    if not drive.is_approved or not drive.is_active:
        flash('This drive is not available.')
        return redirect(url_for('student_dashboard'))

    application = Application(
        student_id=student_id,
        drive_id=drive_id,
        status='Applied'
    )
    db.session.add(application)
    db.session.commit()
    flash(f'Successfully applied for {drive.title}!')
    return redirect(url_for('student_dashboard'))

#preview of the application history of the student
@app.route('/student/applications')
def student_applications():
    if session.get('role') != 'student':
        return redirect(url_for('student_login'))
    student = Student.query.get(session['user_id'])
    applications = Application.query.filter_by(student_id=student.id).all()
    return render_template('student/applications.html',
        student=student,
        applications=applications
    )
#option for admin to view all applications
@app.route('/admin/applications')
def admin_applications():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    applications = Application.query.all()
    return render_template('admin/applications.html', applications=applications)

#option for admin to view student detail
@app.route('/admin/student/<int:id>')
def admin_student_detail(id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    student = Student.query.get_or_404(id)
    applications = Application.query.filter_by(student_id=id).all()
    return render_template('admin/student_detail.html',
        student=student,
        applications=applications
    )

#option for admin to view company detail
@app.route('/admin/company/<int:id>')
def admin_company_detail(id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    company = Company.query.get_or_404(id)
    drives = PlacementDrive.query.filter_by(company_id=id).all()
    return render_template('admin/company_detail.html',
        company=company,
        drives=drives
    )
if __name__ == '__main__':
    app.run(debug=True, port=5004)