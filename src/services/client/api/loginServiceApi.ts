import { prisma } from "config/client";
import { comparePassword, hashPassword } from "src/utils/hash";
import jwt from 'jsonwebtoken';
import 'dotenv/config';

const handleUserLogin = async (username: string, password: string) => {
    const user = await prisma.user.findFirst({
        where: { username },
        include: {
            employee: true, // lấy thông tin nhân viên
            role: true,     // lấy thông tin quyền
        },
    });

    if (!user) {
        throw new Error(`Username: ${username} not found`);
    }

    const isMatch = await comparePassword(password, user.password_hash);
    if (!isMatch) {
        throw new Error(`Invalid password`);
    }

    // had user login (login info) -> define access token
    const payload = {
        id: user.id,
        username: user.username,
        employee_name: user.employee.full_name,
        employee_email: user.employee.email,
        role: user.role.name,
    }
    const secret = process.env.JWT_SECRET;
    const expiresIn: any = process.env.JWT_EXPIRES_IN || "1d";
    const access_token = jwt.sign(payload, secret, { expiresIn });

    await prisma.user.update({
        where: { id: user.id },
        data: { last_login_at: new Date() },
    });

    // Remove password before return for user
    const { password_hash: _, ...userWithoutPassword } = user;

    return {
        access_token,
        user: userWithoutPassword
    };
}

const handleLogout = async (username: string, password: string) => {

}

const handleRegister = async (username: string, email: string, password: string) => {
    // Kiểm tra email nhân viên đã tồn tại chưa
    const existingEmployee = await prisma.employee.findUnique({
        where: { email },
    });
    if (!existingEmployee) {
        throw new Error("Employee email not found — cần tạo employee trước khi đăng ký user.");
    }

    // Kiểm tra username trùng không
    const existingUser = await prisma.user.findUnique({
        where: { username },
    });
    if (existingUser) {
        throw new Error("Username already exists");
    }

    // Hash mật khẩu
    const hashedPassword = await hashPassword(password);

    // Lấy role mặc định 
    const defaultRole = await prisma.role.findUnique({
        where: { name: "Staff" },
    });
    if (!defaultRole) {
        throw new Error("Default role 'Staff' not found — hãy seed role trước");
    }

    // Tạo user mới liên kết với employee
    const newUser = await prisma.user.create({
        data: {
            username,
            password_hash: hashedPassword,
            employee_id: existingEmployee.id,
            role_id: defaultRole.id,
            status: "active",
            is_first_login: true,
        },
        include: {
            employee: true,
            role: true,
        },
    });

    // Ẩn password trước khi trả về
    const { password_hash, ...userSafe } = newUser;
    return userSafe;
};

const handleChangePasswordAPI = async (
    userId: string,
    oldPassword: string,
    newPassword: string
) => {
    //  Tìm user hiện tại
    const user = await prisma.user.findUnique({
        where: { id: userId },
    });

    if (!user) {
        throw new Error("User not found");
    }

    //  Kiểm tra mật khẩu cũ
    const isMatch = await comparePassword(oldPassword, user.password_hash);
    if (!isMatch) {
        throw new Error("Old password is incorrect");
    }

    // Hash mật khẩu mới
    const hashedPassword = await hashPassword(newPassword);

    // Cập nhật mật khẩu mới + bỏ flag is_first_login
    await prisma.user.update({
        where: { id: userId },
        data: {
            password_hash: hashedPassword,
            is_first_login: false,
        },
    });

    // 5️⃣ Trả kết quả
    return { success: true };
};

export {
    handleUserLogin, handleLogout, handleRegister, handleChangePasswordAPI
}
