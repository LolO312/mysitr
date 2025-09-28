// Основной JavaScript для SkillSwap

document.addEventListener('DOMContentLoaded', function() {
    // Инициализация feather icons
    feather.replace();

    // Мобильное меню
    const mobileMenuButton = document.getElementById('mobileMenuButton');
    const mobileMenu = document.getElementById('mobileMenu');

    if (mobileMenuButton && mobileMenu) {
        mobileMenuButton.addEventListener('click', function() {
            mobileMenu.classList.toggle('hidden');
        });
    }

    // Функция для выхода из системы
    const logoutBtn = document.getElementById('logoutBtn');
    const mobileLogoutBtn = document.getElementById('mobileLogoutBtn');

    async function logout() {
        try {
            const response = await fetch('/api/logout', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                }
            });

            const result = await response.json();

            if (result.success) {
                window.location.href = "/";
            } else {
                alert('Ошибка при выходе: ' + result.message);
            }
        } catch (error) {
            console.error('Ошибка:', error);
            alert('Произошла ошибка при выходе из системы');
        }
    }

    if (logoutBtn) {
        logoutBtn.addEventListener('click', logout);
    }

    if (mobileLogoutBtn) {
        mobileLogoutBtn.addEventListener('click', logout);
    }

    // Плавная прокрутка для якорей
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();

            const targetId = this.getAttribute('href');
            if (targetId === '#') return;

            const targetElement = document.querySelector(targetId);
            if (targetElement) {
                targetElement.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Динамическое обновление иконок при изменении DOM
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            if (mutation.addedNodes.length) {
                feather.replace();
            }
        });
    });

    observer.observe(document.body, {
        childList: true,
        subtree: true
    });

    // Инициализация Vanta.js для фона (если элемент существует)
    const vantaBg = document.getElementById('vanta-bg');
    if (vantaBg && typeof VANTA !== 'undefined') {
        VANTA.GLOBE({
            el: "#vanta-bg",
            mouseControls: true,
            touchControls: true,
            gyroControls: false,
            minHeight: 200.00,
            minWidth: 200.00,
            scale: 1.00,
            scaleMobile: 1.00,
            color: 0x6366f1,
            backgroundColor: 0xf1f5f9
        });
    }

    // Анимация появления элементов при прокрутке
    const animateOnScroll = function() {
        const elements = document.querySelectorAll('.skill-card, .stats-card, .match-card');

        elements.forEach(element => {
            const elementTop = element.getBoundingClientRect().top;
            const elementVisible = 150;

            if (elementTop < window.innerHeight - elementVisible) {
                element.classList.add('animate-fade-in');
            }
        });
    };

    // Добавляем класс для анимации
    const style = document.createElement('style');
    style.textContent = `
        .animate-fade-in {
            animation: fadeInUp 0.6s ease-out forwards;
        }

        @keyframes fadeInUp {
            from {
                opacity: 0;
                transform: translateY(30px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
    `;
    document.head.appendChild(style);

    // Запускаем анимацию при загрузке и прокрутке
    window.addEventListener('load', animateOnScroll);
    window.addEventListener('scroll', animateOnScroll);

    // Обработка сообщений между пользователями
    document.querySelectorAll('.message-btn').forEach(button => {
        button.addEventListener('click', function() {
            alert('Функция сообщений будет реализована в ближайшее время!');
        });
    });

    // Обработка добавления в избранное
    document.querySelectorAll('.favorite-btn').forEach(button => {
        button.addEventListener('click', function() {
            const icon = this.querySelector('i');
            if (icon.getAttribute('data-feather') === 'heart') {
                // В реальном приложении здесь был бы запрос к API
                this.innerHTML = '<i data-feather="heart" fill="#ef4444" color="#ef4444"></i>';
                feather.replace();
                alert('Добавлено в избранное!');
            } else {
                // В реальном приложении здесь был бы запрос к API
                this.innerHTML = '<i data-feather="heart"></i>';
                feather.replace();
                alert('Удалено из избранного!');
            }
        });
    });

    // Поиск и фильтрация на странице matches
    const searchInput = document.querySelector('input[type="search"]');
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            const searchTerm = this.value.toLowerCase();
            const matchCards = document.querySelectorAll('.match-card');

            matchCards.forEach(card => {
                const username = card.querySelector('h3').textContent.toLowerCase();
                const bio = card.querySelector('p').textContent.toLowerCase();

                if (username.includes(searchTerm) || bio.includes(searchTerm)) {
                    card.style.display = 'block';
                } else {
                    card.style.display = 'none';
                }
            });
        });
    }

    // Загрузка дополнительных совпадений
    const loadMoreBtn = document.querySelector('#loadMoreBtn');
    if (loadMoreBtn) {
        loadMoreBtn.addEventListener('click', function() {
            this.textContent = 'Загрузка...';
            this.disabled = true;

            // Имитация загрузки
            setTimeout(() => {
                alert('Дополнительные совпадения будут загружены в следующем обновлении!');
                this.textContent = 'Показать еще';
                this.disabled = false;
            }, 1000);
        });
    }
});

// Утилитарные функции
const SkillSwap = {
    // Показать уведомление
    showNotification: function(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 z-50 p-4 rounded-lg shadow-lg text-white ${
            type === 'success' ? 'bg-green-500' :
            type === 'error' ? 'bg-red-500' :
            'bg-blue-500'
        }`;
        notification.textContent = message;

        document.body.appendChild(notification);

        setTimeout(() => {
            notification.remove();
        }, 3000);
    },

    // Форматирование даты
    formatDate: function(dateString) {
        const options = { year: 'numeric', month: 'long', day: 'numeric' };
        return new Date(dateString).toLocaleDateString('ru-RU', options);
    },

    // Подсветка текста в результатах поиска
    highlightText: function(text, searchTerm) {
        if (!searchTerm) return text;

        const regex = new RegExp(`(${searchTerm})`, 'gi');
        return text.replace(regex, '<mark>$1</mark>');
    },

    // Функция для начала чата
    startChat: async function(userEmail) {
        try {
            const response = await fetch('/api/start_chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    other_user_email: userEmail
                })
            });

            const result = await response.json();

            if (result.success) {
                window.location.href = `/chat/${result.chat_id}`;
            } else {
                alert('Ошибка создания чата: ' + result.message);
            }
        } catch (error) {
            console.error('Ошибка:', error);
            alert('Произошла ошибка при создании чата');
        }
    },

    // Функция для жалобы на сообщение
    reportMessage: async function(messageId, reason) {
        if (!reason) {
            reason = prompt('Причина жалобы:');
            if (!reason) return;
        }

        try {
            const response = await fetch('/api/report_message', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({message_id: messageId, reason})
            });

            const result = await response.json();

            if (result.success) {
                alert('Жалоба отправлена администраторам. Спасибо!');
            } else {
                alert('Ошибка отправки жалобы: ' + result.message);
            }
        } catch (error) {
            console.error('Ошибка:', error);
            alert('Произошла ошибка при отправке жалобы');
        }
    },

    // Функция обновления капчи
    refreshCaptcha: async function(type) {
        try {
            const response = await fetch('/api/captcha');
            const result = await response.json();

            if (result.success) {
                if (type === 'login') {
                    document.getElementById('login_captcha_id').value = result.captcha_id;
                    document.getElementById('login_captcha_display').textContent = result.captcha_text;
                    document.getElementById('login_captcha').value = '';
                } else {
                    document.getElementById('reg_captcha_id').value = result.captcha_id;
                    document.getElementById('reg_captcha_display').textContent = result.captcha_text;
                    document.getElementById('reg_captcha').value = '';
                }
            }
        } catch (error) {
            console.error('Ошибка обновления капчи:', error);
            alert('Ошибка обновления капчи');
        }
    },

    // Функция загрузки аватара
    uploadAvatar: async function(file) {
        const formData = new FormData();
        formData.append('avatar', file);

        try {
            const response = await fetch('/api/upload_avatar', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (result.success) {
                return { success: true, avatar_url: result.avatar_url };
            } else {
                return { success: false, message: result.message };
            }
        } catch (error) {
            console.error('Ошибка:', error);
            return { success: false, message: 'Произошла ошибка при загрузке аватара' };
        }
    }
};

// Глобальные функции для использования в HTML
async function startChat(userEmail) {
    await SkillSwap.startChat(userEmail);
}

async function reportMessage(messageId, reason) {
    await SkillSwap.reportMessage(messageId, reason);
}

// Экспорт для использования в других модулях
if (typeof module !== 'undefined' && module.exports) {
    module.exports = SkillSwap;
}