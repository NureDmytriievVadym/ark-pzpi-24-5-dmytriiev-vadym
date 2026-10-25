#![allow(
    dead_code,
    non_camel_case_types,
    non_snake_case,
    non_upper_case_globals
)]

//! Стислі приклади правил оформлення коду Rust із доповіді № 1.
//! Кожна пара демонструє однакову або близьку поведінку до і після змін.

// 1. ВАЖЛИВІСТЬ УЗГОДЖЕНИХ ПРАВИЛ
mod consistent_style {
    // До: зміст важко зчитати через стисле оформлення та невиразні назви.
    pub fn f(x: u32)->bool{x>=18}

    // Після: стандартне оформлення та назви одразу пояснюють намір.
    pub fn is_adult(age: u32) -> bool {
        age >= 18
    }
}

// 2. СТРУКТУРА КОДУ
mod code_structure {
    // До: різні предметні області змішані в одному модулі.
    mod before {
        pub struct User;
        pub struct Invoice;
        pub fn save_user(_: &User) {}
        pub fn pay_invoice(_: &Invoice) {}
    }

    // Після: код згруповано у модулі за предметною областю.
    mod after {
        pub mod users {
            pub struct User;
            pub fn save(_: &User) {}
        }

        pub mod invoices {
            pub struct Invoice;
            pub fn pay(_: &Invoice) {}
        }
    }
}

// 3. ФОРМАТУВАННЯ КОДУ
mod formatting {
    // До: немає пробілів, рядок перевантажений, перелік без кінцевої коми.
    pub fn before(a:i32,b:i32,c:i32)->i32{if a>0{a+b+c}else{0}}

    // Після: 4 пробіли, блочний відступ і читабельне розбиття рядків.
    pub fn after(first: i32, second: i32, third: i32) -> i32 {
        if first > 0 {
            first + second + third
        } else {
            0
        }
    }

    // Після: багаторядковий перелік має кому після останнього елемента.
    pub const COLORS: [&str; 3] = [
        "red",
        "green",
        "blue",
    ];
}

// 4. ІМЕНУВАННЯ СУТНОСТЕЙ
mod naming {
    // До: префікси str/u/b — угорська нотація; назви містять скорочення,
    // не відповідають регістрам Rust, а гетер має зайвий префікс get_.
    mod usrMgr {
        pub struct user_profile {
            strUsrName: String,
            uUsrCnt: usize,
            bActive: bool,
        }

        pub const maxUsers: usize = 100;

        impl user_profile {
            pub fn New(strUsrName: String) -> Self {
                Self { strUsrName, uUsrCnt: 0, bActive: true }
            }

            pub fn GetUsrCnt(&self) -> usize {
                self.uUsrCnt
            }

            pub fn GetActive(&self) -> bool {
                self.bActive
            }
        }
    }

    // Після: модуль і функції — snake_case, тип — PascalCase,
    // константа — SCREAMING_SNAKE_CASE; назви не містять неясних скорочень.
    mod user_profiles {
        pub struct UserProfile { user_count: usize, active: bool }

        pub const MAX_USERS: usize = 100;

        impl UserProfile {
            pub fn new() -> Self { Self { user_count: 0, active: true } }
            pub fn user_count(&self) -> usize { self.user_count }
            pub fn is_active(&self) -> bool { self.active }
        }
    }

    // До: магічне число не пояснює обмеження.
    pub fn can_retry_before(attempts: u8) -> bool {
        attempts < 3
    }

    // Після: іменована константа розкриває зміст значення.
    const MAX_RETRIES: u8 = 3;
    pub fn can_retry_after(attempts: u8) -> bool {
        attempts < MAX_RETRIES
    }
}

// 5. КОМЕНТАРІ ТА ДОКУМЕНТУВАННЯ
mod comments_and_docs {
    // До: коментар повторює очевидну операцію.
    pub fn total_before(price: u32, tax: u32) -> u32 {
        // Додаємо податок до ціни.
        price + tax
    }

    // Після: окремий короткий коментар пояснює причину рішення.
    pub fn total_after(price: u32, tax: u32) -> u32 {
        // Податок уже округлено платіжною системою.
        price + tax
    }

    // До: звичайний коментар не утворює документацію публічного API.
    // Ділить суму на кількість платежів.
    pub fn split_before(total: u32, payments: u32) -> u32 {
        total / payments
    }

    /// Ділить суму порівну між платежами.
    ///
    /// # Panics
    ///
    /// Панікує, якщо `payments` дорівнює нулю.
    ///
    /// # Examples
    ///
    /// ```ignore
    /// assert_eq!(split_after(100, 4), 25);
    /// ```
    pub fn split_after(total: u32, payments: u32) -> u32 {
        assert!(payments > 0, "кількість платежів має бути додатною");
        total / payments
    }
}

// 6. ТЕСТИ ТА КОДУВАННЯ НА ОСНОВІ ТЕСТУВАННЯ
mod testing_and_tdd {
    // До: назва тесту не описує сценарій, перевіряється лише один результат.
    #[cfg(test)]
    mod before {
        #[test]
        fn it_works() {
            assert_eq!(2 + 2, 4);
        }
    }

    // Після TDD: поведінку спершу задає тест, потім реалізує функція.
    pub fn shipping_cost(order_total: u32) -> u32 {
        if order_total >= 1_000 { 0 } else { 100 }
    }

    #[cfg(test)]
    mod after {
        use super::shipping_cost;

        #[test]
        fn shipping_is_free_at_threshold() {
            assert_eq!(shipping_cost(1_000), 0);
        }

        #[test]
        fn shipping_is_paid_below_threshold() {
            assert_eq!(shipping_cost(999), 100);
        }
    }
}

// 7. ІНСТРУМЕНТИ ПІДТРИМКИ ЯКОСТІ
mod quality_tools {
    // До: Clippy попередить про зайвий return.
    pub fn double_before(number: i32) -> i32 {
        return number * 2;
    }

    // Після: ідіоматичний вираз без зайвої конструкції.
    pub fn double_after(number: i32) -> i32 {
        number * 2
    }
}

fn main() {
    // Перевірки для локального запуску прикладу:
    // rustfmt: rustfmt --check code-examples-code-conventions.rs
    // Clippy:  cargo clippy --all-targets
    // тести:   cargo test
    assert_eq!(formatting::after(1, 2, 3), 6);
    assert_eq!(quality_tools::double_after(4), 8);
}
