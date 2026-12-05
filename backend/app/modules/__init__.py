# Импорт моделей всех модулей, чтобы они попали в Base.metadata (нужно для alembic)
from app.modules.billing import models as billing_models
from app.modules.generations import models as generations_models
