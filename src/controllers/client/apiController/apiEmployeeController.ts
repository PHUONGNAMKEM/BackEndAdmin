import dayjs, { Dayjs } from "dayjs";
import { Request, Response } from "express";
import { handleAddTypeofGoalToGoalType, handleCreateGoal, handleCreateTypeofGoal, handleDeleteAllTypeofGoal, handleDeleteGoal, handleDeleteTypeofGoalOnGoalType, handleGetAllGoalAPI, handleGetAllGoalByUserIdAPI, handleGetAllTypeofGoal, handleGetGoalById, handleGetTypeofGoal, handleUpdateGoal, handleUpdateTypeofGoal } from "services/client/api/goalServiceApi";
import jwt from "jsonwebtoken";
import { deadlineValidation } from "config/deadlineValidation";
import { Prisma } from "@prisma/client";
import { handleCreateEmployee, handleGetAllEmployee, handleGetAllEmployeeFiltered } from "services/client/api/employeeServiceApi";


const updateGoalAPI = async (req: Request, res: Response) => {
    try {
        const { id } = req.params;
        let { title, description, endDate, isPublic } = req.body;
        const file = req.file;
        const backgroundFileUpload = file?.filename ?? "background_default.jpg";

        if (!title || !description || !endDate) {
            return res.status(400).json({ message: "Missing required fields" });
        }

        isPublic = isPublic === true || isPublic === 'true';

        const goalUpdated = await handleUpdateGoal(+id, title, description, new Date(endDate), isPublic, backgroundFileUpload);
        // const io = req.app.get('io');
        // io.emit("goalUpdated");

        res.status(201).json({
            data: goalUpdated,
            message: "Goal updated successfully",
            success: true,
            statusCode: 201
        })
    } catch (error) {
        return res.status(500).json({
            message: "Update User Failed",
            error: (error as Error).message
        });
    }
}

const getAllGoalByUserIdAPI = async (req: Request, res: Response) => {
    try {
        const authHeader = req.headers.authorization;
        if (!authHeader || !authHeader.startsWith("Bearer ")) {
            return res.status(401).json({ message: "No token provided" });
        }

        const token = authHeader.split(" ")[1];
        // Giải mã token
        const decoded: any = jwt.verify(token, process.env.JWT_SECRET as string);

        // Lấy idUser từ payload JWT
        const idUser = decoded.id;

        const goals = await handleGetAllGoalByUserIdAPI(+idUser);

        res.status(200).json({
            data: goals,
            message: "Goal fetched info successfully",
            success: true,
            statusCode: 200
        })
    } catch (error) {
        return res.status(401).json({ message: "Invalid or expired token", error: error.message });
    }
}

const getGoalByIdAPI = async (req: Request, res: Response) => {
    const { id } = req.params;
    const goals = await handleGetGoalById(+id);

    // const io = req.app.get('io');
    // io.emit("goalUpdated");

    res.status(200).json({
        data: goals,
        message: "Goal fetched successfully",
        success: true,
        statusCode: 200
    })
}

const deleteGoalAPI = async (req: Request, res: Response) => {
    try {
        const { id } = req.params;
        const goals = await handleDeleteGoal(+id);

        // const io = req.app.get('io');
        // io.emit("goalUpdated");  // truyền (phát) về cho client biết 

        res.status(200).json({
            data: goals,
            message: "Goal deleted successfully",
            success: true,
            statusCode: 200
        })
    } catch (error) {
        res.status(500).json({
            message: "Goal Deleted Failed", error
        });
    }
}

const getAllEmployeeAPI = async (req: Request, res: Response) => {
    try {
        const current = req.query.current ? parseInt(req.query.current as string) : 1;
        const pageSize = req.query.pageSize ? parseInt(req.query.pageSize as string) : 10;

        const employees = await handleGetAllEmployee(current, pageSize);

        res.status(200).json({
            data: employees,
            message: "Employee list fetched successfully",
            success: true,
            statusCode: 200
        })
    } catch (error) {
        return res.status(500).json({
            statusCode: 500,
            message: "Get Employee list Failed",
            error: (error as Error).message
        });
    }
}

const createEmployeeAPI = async (req: Request & { savedFileUrl?: string }, res: Response) => {
    try {

        const { full_name, gender, dob, cccd, email, phone, address, hire_date, department_id, position_id, status } = req.body;
        // const file = req.file;
        // const avatarFile = file?.filename ?? "background_default.jpg";
        const baseUrl = `${req.protocol}://${req.get('host')}`;
        const avatar_url = `${baseUrl}${req.savedFileUrl}` || '/images/backgroundHRM/background_default.png';
        const employees = await handleCreateEmployee(full_name, gender, dob, cccd, email, phone, address, hire_date, department_id, position_id, status, avatar_url);

        res.status(200).json({
            data: employees,
            message: "Employee create successfully",
            success: true,
            statusCode: 200
        })
    } catch (error) {
        return res.status(500).json({
            statusCode: 500,
            message: "Employee create Failed",
            error: (error as Error).message
        });
    }
}


const getFilteredEmployeeAPI = async (req: Request, res: Response) => {
    try {
        const { current = 1, pageSize = 10, gender, status, department_id, position_id } = req.query;

        // Xây điều kiện lọc động
        const where: any = {};
        if (gender) where.gender = gender;
        if (status) where.status = status;
        if (department_id) where.department_id = department_id;
        if (position_id) where.position_id = position_id;

        const result = await handleGetAllEmployeeFiltered(Number(current), Number(pageSize), where);

        return res.status(200).json({
            success: true,
            statusCode: 200,
            message: "Filtered employees fetched successfully",
            data: result,
        });
    } catch (error: any) {
        console.error("Error fetching filtered employees:", error);
        res.status(500).json({
            success: false,
            message: error.message || "Internal Server Error",
            statusCode: 500,
        });
    }
};

export {
    getAllEmployeeAPI, createEmployeeAPI, getFilteredEmployeeAPI
}