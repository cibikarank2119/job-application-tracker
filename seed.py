from connect import app, db, Job

with app.app_context():
    db.create_all()

    if Job.query.count() == 0:
        db.session.add(Job(company="TCS", role="System Engineer"))
        db.session.add(Job(company="Zoho", role="Developer"))
        db.session.add(Job(company="Infosys", role="Tester"))
        db.session.commit()

    for job in Job.query.all():
        print(job.company, "-", job.role, "-", job.status)