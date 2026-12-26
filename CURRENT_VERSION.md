# Current Elective Selection Website

This document describes the website as it exists now.

## Overview

The website is a Streamlit and SQLite elective-selection system for students and
administrators. It supports course browsing, seat tracking, student selections,
verification-protected changes, admin management, exports, and light/dark themes.

## Student Features

### Course browsing

- Search courses by code, name, or faculty
- Filter courses by all courses, seats available, or full courses
- Sort courses by code, available seats, or faculty
- View courses in two-column cards
- See availability badges:
  - Available
  - Filling fast
  - Full
- View seat occupancy as a progress bar and percentage

### Selection workflow

- Enter a student name and USN
- Create a private verification code
- Select up to three electives
- Use preference order for selections
- Validate USN format
- Prevent duplicate selections
- Prevent selecting full courses
- Block selections after the deadline

### Manage selections

- Verify the USN and private code before viewing choices
- View current choices and remaining choice count
- See preference, course code, course name, faculty, and selection date
- Change a selection after confirmation
- Drop a selection after confirmation
- Download a text selection receipt

### Guidance and feedback

- Expandable "How it works" instructions
- Three-step progress indicator
- Deadline status banner
- Success and error messages
- Clear warnings when no seats are available

## Dashboard

The dashboard displays:

- Number of electives
- Seats available
- Seat utilization percentage
- Selection deadline
- Selection-open or selection-closed status

## Admin Features

Admin tools are protected by a shared password.

### Admin dashboard

- Number of courses
- Number of selections
- Number of students
- Number of full courses

### Elective management

- Add electives with course code, name, faculty, and seat limit
- Edit course details and seat limits
- Delete electives that have no selections
- Prevent reducing a seat limit below current enrolment
- Prevent duplicate course codes

### Deadline management

- Set the selection deadline
- Display the deadline in the student dashboard
- Prevent student changes after the deadline

### Audit log

- Record selection, change, and drop actions
- Store USN, elective, action details, and timestamp
- Display the latest audit records in the admin area

### Exports

- Download course enrolment as CSV
- Download all student selections as CSV
- Download a student selection receipt as text

## Themes

The app includes a sidebar theme switch.

### Light theme

- Soft pastel blue, lavender, and rose hero
- White surfaces
- Light borders and muted text
- Pastel status banners and badges

### Dark theme

- Deep navy and slate background
- Dark surfaces and borders
- Light text with suitable contrast
- Muted lavender and blue accents
- Dark-friendly inputs and tables

The theme switch preserves the selected theme during the current session.

## Security and Privacy

- Admin password is configured through `ADMIN_PASSWORD` or Streamlit secrets
- Student verification codes are hashed with SHA-256 before storage
- Student changes require the private verification code
- Admin actions require a password
- Confirmation checkboxes are required before changing or dropping selections
- The database uses foreign keys and transaction rollback

## Database

The SQLite database is stored at the project folder's `electives.db` path.

### Tables

- `electives`
- `selections`
- `settings`
- `audit_log`

### Database behavior

- Automatic table creation
- Migration support for existing databases
- Timestamp fields for created and updated records
- Indexes for USN, elective, and audit lookups
- Transaction locking for seat checks
- Seat-limit validation
- Duplicate-selection protection

## Accessibility and Responsive Design

- Keyboard focus indicators
- Descriptive labels
- Password fields for sensitive codes
- Mobile-responsive padding and hero layout
- Availability conveyed by text and colour
- Wide tables and full-width action buttons

## Configuration

Admin access requires one of the following:

```powershell
$env:ADMIN_PASSWORD = "choose-a-strong-password"
```

Or:

```toml
admin_password = "replace-with-a-strong-password"
```

in `.streamlit/secrets.toml`.

An example secrets file is provided at:

`.streamlit/secrets.toml.example`

## Validation Completed

- Python syntax compilation
- Streamlit AppTest for the app
- Light/dark theme state test
- Database smoke test
- Student select/change/drop/audit flow test
- HTTP 200 runtime startup check
