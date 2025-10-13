import { Gender, StatusEmployee } from "@prisma/client";
import { prisma } from "config/client";
import 'dotenv/config';
import { paginate } from "src/utils/pagination.util";

const handleGetAllDepartment = async (current: number, pageSize: number) => {
    const { result, meta } = await paginate({
        model: "department",
        current,
        pageSize,
    });


    return {
        meta,
        result,
    };
}

const handleCreateEmployee = async (full_name: string, gender: Gender, dob: string, cccd: string, email: string, phone: string, address: string, hire_date: string, department_id: string, position_id: string, status: StatusEmployee, avatar_url: string) => {
    const count = await prisma.employee.count();
    const code = `EMP${String(count + 1).padStart(3, "0")}`;

    const newEmployee = await prisma.employee.create({
        data: {
            code,
            full_name,
            gender,
            dob: dob ? new Date(dob) : null,
            cccd,
            email,
            phone,
            address,
            hire_date: new Date(hire_date),
            department: {
                connect: { id: department_id },
            },
            position: {
                connect: { id: position_id },
            },
            status,
            avatar_url
        }
    });

    return newEmployee;
}

export {
    handleGetAllDepartment, handleCreateEmployee
}
