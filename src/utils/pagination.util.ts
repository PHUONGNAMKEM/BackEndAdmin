import { prisma } from "../config/client";

interface PaginationParams {
    model: keyof typeof prisma;
    current?: number;
    pageSize?: number;
    where?: any;
    orderBy?: any;
    select?: any;
    include?: any;
}

export const paginate = async ({
    model,
    current = 1,
    pageSize = 10,
    where = {},
    orderBy,
    select,
    include,
}: PaginationParams) => {
    const prismaModel = (prisma as any)[model];

    const total = await prismaModel.count({ where }); // tổng số bản ghi

    const result = await prismaModel.findMany({
        skip: (current - 1) * pageSize, // offset
        take: pageSize, // limit
        where,
        orderBy,
        select,
        include,
    });

    const pages = Math.ceil(total / pageSize); // tổng số trang theo pageSize

    return {
        meta: {
            current,
            pageSize,
            pages,
            total,
        },
        result,
    };
};
