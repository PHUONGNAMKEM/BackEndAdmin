import { prisma } from "config/client";
import { Request, Response } from "express";
import { handleChangePasswordAPI, handleRegister, handleUserLogin } from "services/client/api/loginServiceApi";
import { hashPassword } from "src/utils/hash";

const loginAPI = async (req: Request, res: Response) => {
    const { username, password } = req.body;

    try {
        const { access_token, user } = await handleUserLogin(username, password);
        res.status(201).json({
            statusCode: 201,
            message: "Login successful",
            data: {
                access_token,
                user
            }
        })
    } catch (error) {
        res.status(401).json({
            statusCode: 401,
            data: null,
            message: error.message
        })
    }
}

const logoutAPI = async (req: Request, res: Response) => {
    return res.status(200).json({
        statusCode: 200,
        message: "Logout successful",
        data: null
    });
}

const getAccountAPI = async (req: Request, res: Response) => {
    try {
        if (!req.user) {
            return res.status(401).json({
                data: null,
                message: "Unauthorized, user not existed"
            });
        }

        return res.status(200).json({
            data: {
                user: req.user
            },
            message: "Get account successfully"
        });
    } catch (err) {
        return res.status(500).json({
            data: null,
            message: "Server error"
        });
    }
}

const registerAPI = async (req: Request, res: Response) => {
    try {
        const { username, email, password } = req.body;

        if (!username || !email || !password) {
            return res.status(400).json({
                message: "Username, email, and password are required",
            });
        }

        const userCreated = await handleRegister(username, email, password);

        res.status(201).json({
            data: userCreated,
            message: "User created successfully",
            success: true,
            statusCode: 201,
        });
    } catch (error: any) {
        return res.status(500).json({
            message: "(Register) Create User Failed",
            error: error.message,
        });
    }
};

const changePasswordAPI = async (req: Request, res: Response) => {
    try {
        const userId = (req as any).user?.id;
        const { oldPassword, newPassword } = req.body;

        if (!userId) {
            return res.status(401).json({ message: "Unauthorized" });
        }

        if (!oldPassword || !newPassword) {
            return res.status(400).json({ message: "Missing oldPassword or newPassword" });
        }

        const result = await handleChangePasswordAPI(userId, oldPassword, newPassword);

        if (result.success) {
            return res.status(200).json({
                message: "Changed password successfully",
                success: true,
                statusCode: 200,
            });
        }

    } catch (error: any) {
        console.error("Change password error:", error);
        res.status(500).json({
            message: "Changed password failed. " + error.message,
            success: true,
            statusCode: 201,
        });
    }
};
export {
    loginAPI, logoutAPI, getAccountAPI, registerAPI, changePasswordAPI
}