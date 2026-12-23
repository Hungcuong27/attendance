class DomainError(Exception):
    """Base class for business-rule violations. `code` is stable for the mobile app."""

    code = "domain_error"
    status = 422


class NoFaceError(DomainError):
    code = "no_face"


class MultipleFacesError(DomainError):
    code = "multiple_faces"


class LowQualityError(DomainError):
    code = "low_quality"


class InvalidImageError(DomainError):
    code = "invalid_image"


class SpoofError(DomainError):
    code = "spoof_suspected"


class FaceMismatchError(DomainError):
    code = "face_mismatch"


class OutsideWorkplaceError(DomainError):
    code = "outside_workplace"


class InaccurateLocationError(DomainError):
    code = "inaccurate_location"


class ConsentRequiredError(DomainError):
    code = "consent_required"


class EnrollmentError(DomainError):
    code = "enrollment_rejected"


class NotEnrolledError(DomainError):
    code = "not_enrolled"


class EmployeeNotFoundError(DomainError):
    code = "employee_not_found"
    status = 404


class EmployeeExistsError(DomainError):
    code = "employee_exists"
    status = 409
