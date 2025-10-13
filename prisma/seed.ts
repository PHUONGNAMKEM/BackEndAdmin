import { PrismaClient } from '@prisma/client';
import bcrypt from 'bcrypt';

const prisma = new PrismaClient();

async function main() {
    console.log('Bắt đầu seeding dữ liệu...');

    // === ROLES ===
    const adminRole = await prisma.role.upsert({
        where: { name: 'Admin' },
        update: {},
        create: {
            name: 'Admin',
            description: 'Toàn quyền hệ thống',
        },
    });

    const hrRole = await prisma.role.upsert({
        where: { name: 'HR' },
        update: {},
        create: {
            name: 'HR',
            description: 'Quản lý nhân sự và hợp đồng',
        },
    });

    const staffRole = await prisma.role.upsert({
        where: { name: 'Staff' },
        update: {},
        create: {
            name: 'Staff',
            description: 'Nhân viên thông thường',
        },
    });

    // === DEPARTMENTS ===
    const departments = await prisma.$transaction([
        prisma.department.create({
            data: { name: 'Phòng Kỹ thuật', description: 'Phụ trách phát triển và bảo trì hệ thống' },
        }),
        prisma.department.create({
            data: { name: 'Phòng Kinh doanh', description: 'Quản lý khách hàng và doanh số' },
        }),
        prisma.department.create({
            data: { name: 'Phòng Nhân sự', description: 'Tuyển dụng và quản lý nhân viên' },
        }),
        prisma.department.create({
            data: { name: 'Phòng Tài chính', description: 'Kế toán, chi phí, và lương thưởng' },
        }),
    ]);

    // === POSITIONS ===
    const positions = await prisma.$transaction([
        prisma.position.create({ data: { name: 'Trưởng phòng', level: 'Manager' } }),
        prisma.position.create({ data: { name: 'Nhân viên', level: 'Staff' } }),
        prisma.position.create({ data: { name: 'Thực tập sinh', level: 'Intern' } }),
        prisma.position.create({ data: { name: 'Kỹ sư phần mềm', level: 'Engineer' } }),
    ]);

    // === EMPLOYEES ===
    const employees = await prisma.$transaction([
        prisma.employee.create({
            data: {
                code: 'EMP001',
                full_name: 'Nguyễn Văn An',
                gender: 'male',
                dob: new Date('1990-05-12'),
                cccd: '012345678901',
                email: 'an.nguyen@company.com',
                phone: '0901234567',
                address: 'Quận 1, TP.HCM',
                hire_date: new Date('2020-01-10'),
                status: 'active',
                department_id: departments[0].id, // Kỹ thuật
                position_id: positions[0].id, // Trưởng phòng
                avatar_url: 'https://randomuser.me/api/portraits/men/32.jpg',
            },
        }),
        prisma.employee.create({
            data: {
                code: 'EMP002',
                full_name: 'Trần Thị Bình',
                gender: 'female',
                dob: new Date('1995-03-18'),
                cccd: '098765432109',
                email: 'binh.tran@company.com',
                phone: '0908765432',
                address: 'Quận Bình Thạnh, TP.HCM',
                hire_date: new Date('2021-06-05'),
                status: 'active',
                department_id: departments[1].id, // Kinh doanh
                position_id: positions[1].id, // Nhân viên
                avatar_url: 'https://randomuser.me/api/portraits/women/44.jpg',
            },
        }),
        prisma.employee.create({
            data: {
                code: 'EMP003',
                full_name: 'Lê Quốc Cường',
                gender: 'male',
                dob: new Date('1998-09-02'),
                cccd: '087654321098',
                email: 'cuong.le@company.com',
                phone: '0909988776',
                address: 'Thủ Đức, TP.HCM',
                hire_date: new Date('2022-03-14'),
                status: 'active',
                department_id: departments[2].id, // Nhân sự
                position_id: positions[3].id, // Kỹ sư phần mềm
                avatar_url: 'https://randomuser.me/api/portraits/men/45.jpg',
            },
        }),
        prisma.employee.create({
            data: {
                code: 'EMP004',
                full_name: 'Phạm Thị Duyên',
                gender: 'female',
                dob: new Date('2000-12-20'),
                cccd: '076543210987',
                email: 'duyen.pham@company.com',
                phone: '0911222333',
                address: 'Gò Vấp, TP.HCM',
                hire_date: new Date('2023-07-01'),
                status: 'inactive',
                department_id: departments[3].id, // Tài chính
                position_id: positions[2].id, // Thực tập sinh
                avatar_url: 'https://randomuser.me/api/portraits/women/52.jpg',
            },
        }),
    ]);

    // === USERS ===
    const salt = await bcrypt.genSalt(10);

    await prisma.$transaction([
        prisma.user.create({
            data: {
                employee_id: employees[0].id,
                username: 'admin',
                password_hash: await bcrypt.hash('admin123', salt),
                role_id: adminRole.id,
                status: 'active',
            },
        }),
        prisma.user.create({
            data: {
                employee_id: employees[1].id,
                username: 'binhtran',
                password_hash: await bcrypt.hash('123456', salt),
                role_id: staffRole.id,
                status: 'active',
            },
        }),
        prisma.user.create({
            data: {
                employee_id: employees[2].id,
                username: 'cuongle',
                password_hash: await bcrypt.hash('Aa@123', salt),
                role_id: hrRole.id,
                status: 'active',
            },
        }),
    ]);

    console.log('Seeding hoàn tất!');
}

main()
    .catch((e) => {
        console.error(e);
        process.exit(1);
    })
    .finally(async () => {
        await prisma.$disconnect();
    });
