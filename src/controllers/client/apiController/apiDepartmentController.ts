import dayjs, { Dayjs } from "dayjs";
import { Request, Response } from "express";
import { handleAddTypeofGoalToGoalType, handleCreateGoal, handleCreateTypeofGoal, handleDeleteAllTypeofGoal, handleDeleteGoal, handleDeleteTypeofGoalOnGoalType, handleGetAllGoalAPI, handleGetAllGoalByUserIdAPI, handleGetAllTypeofGoal, handleGetGoalById, handleGetTypeofGoal, handleUpdateGoal, handleUpdateTypeofGoal } from "services/client/api/goalServiceApi";
import jwt from "jsonwebtoken";
import { deadlineValidation } from "config/deadlineValidation";
import { Prisma } from "@prisma/client";
import { handleCreateEmployee, handleGetAllEmployee } from "services/client/api/employeeServiceApi";
import { handleGetAllDepartment } from "services/client/api/departmentServiceApi";



const getAllDepartmentAPI = async (req: Request, res: Response) => {
    try {
        const current = req.query.current ? parseInt(req.query.current as string) : 1;
        const pageSize = req.query.pageSize ? parseInt(req.query.pageSize as string) : 10;

        const employees = await handleGetAllDepartment(current, pageSize);

        res.status(200).json({
            data: employees,
            message: "Department list fetched successfully",
            success: true,
            statusCode: 200
        })
    } catch (error) {
        return res.status(500).json({
            statusCode: 500,
            message: "Get Department list Failed",
            error: (error as Error).message
        });
    }
}

const createEmployeeAPI = async (req: Request, res: Response) => {
    try {

        const { full_name, gender, dob, cccd, email, phone, address, hire_date, department_id, position_id, status } = req.body;
        const file = req.file;
        const avatarFile = file?.filename ?? "background_default.jpg";
        const employees = await handleCreateEmployee(full_name, gender, dob, cccd, email, phone, address, hire_date, department_id, position_id, status, avatarFile);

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


export {
    getAllDepartmentAPI, createEmployeeAPI
}